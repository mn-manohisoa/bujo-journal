"""Authentification multi-utilisateurs et chiffrement des journaux Bullet Journal.

Idée principale : chaque utilisateur possède un sel aléatoire unique et une
empreinte dérivée par ``PBKDF2-HMAC-SHA256`` (600 000 itérations). La clé de
chiffrement symétrique (``Fernet``) est dérivée à la volée depuis le mot de
passe : elle n'est jamais enregistrée sur disque.

Example:
    Enregistrement d'un utilisateur et rechargement de son journal chiffré::

        from bujo.security import UserStore

        store = UserStore("./donnees_utilisateurs")
        journal = store.register_user("alice", "MotDePasseFort!")
        journal.add_task("Préparer la soutenance")
        store.save_user_journal("alice", "MotDePasseFort!", journal)
        restored = store.authenticate("alice", "MotDePasseFort!")
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import logging
import os
import re
from pathlib import Path
from typing import Any

from cryptography.fernet import Fernet, InvalidToken

from bujo.exceptions import AuthenticationError, PersistenceError
from bujo.journal import Journal
from bujo.models import validate_name

logger = logging.getLogger(__name__)

# Paramètres cryptographiques (recommandations OWASP pour PBKDF2-HMAC-SHA256).
_PBKDF2_ITERATIONS = 600_000
_SALT_SIZE = 16

#: Longueur minimale d'un mot de passe lors de la création d'un compte.
MIN_PASSWORD_LENGTH = 8

# L'identifiant sert aussi de nom de fichier : seuls des caractères sans
# danger sont acceptés (pas de « / », de « .. » ni d'accents).
_USERNAME_PATTERN = re.compile(r"[A-Za-z0-9_-]{1,32}")


def validate_username(username: str) -> str:
    """Nettoie et contrôle un identifiant d'utilisateur.

    L'identifiant donne son nom au fichier du journal chiffré : il ne doit
    donc pas permettre d'écrire en dehors du dossier des utilisateurs.

    Args:
        username: Identifiant saisi.

    Returns:
        L'identifiant sans espaces en début et fin.

    Raises:
        EmptyNameError: Si l'identifiant est vide.
        AuthenticationError: S'il contient autre chose que des lettres non
            accentuées, des chiffres, « - » ou « _ », ou s'il dépasse
            32 caractères.
    """
    clean_user = validate_name(username)
    if not _USERNAME_PATTERN.fullmatch(clean_user):
        raise AuthenticationError(
            "L'identifiant ne peut contenir que des lettres sans accent, des "
            "chiffres, « - » et « _ » (32 caractères au plus)."
        )
    return clean_user


# ----------------------------------------------------------------------
# Dérivation de clé et vérification des mots de passe
# ----------------------------------------------------------------------


def _derive_key_bytes(password: str, salt: bytes) -> bytes:
    """Dérive 32 octets depuis un mot de passe et un sel via PBKDF2-HMAC-SHA256.

    Args:
        password: Mot de passe en clair.
        salt: Sel binaire aléatoire.

    Returns:
        Une clé brute de 32 octets.

    Raises:
        AuthenticationError: Si le mot de passe est vide ou n'est pas une chaîne.
    """
    if not isinstance(password, str) or not password:
        raise AuthenticationError("Le mot de passe ne peut pas être vide.")
    return hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        _PBKDF2_ITERATIONS,
        dklen=32,
    )


def hash_password(password: str, salt: bytes | None = None) -> tuple[str, str]:
    """Calcule l'empreinte PBKDF2 d'un mot de passe avec un sel aléatoire.

    Args:
        password: Mot de passe en clair.
        salt: Sel binaire facultatif (généré aléatoirement si absent).

    Returns:
        Un couple ``(salt_hex, hash_hex)`` prêt à être enregistré en JSON.

    Raises:
        AuthenticationError: Si le mot de passe est vide.
    """
    actual_salt = os.urandom(_SALT_SIZE) if salt is None else salt
    derived = _derive_key_bytes(password, actual_salt)
    return actual_salt.hex(), derived.hex()


def verify_password(password: str, salt_hex: str, expected_hash_hex: str) -> bool:
    """Vérifie un mot de passe en temps constant contre une empreinte enregistrée.

    Utilise ``hmac.compare_digest`` pour éviter les attaques temporelles
    (timing attacks) lors de la comparaison des empreintes.

    Args:
        password: Mot de passe saisi lors de la connexion.
        salt_hex: Sel hexadécimal enregistré.
        expected_hash_hex: Empreinte hexadécimale attendue.

    Returns:
        ``True`` si le mot de passe correspond, ``False`` sinon.
    """
    if not isinstance(password, str) or not password:
        return False
    salt = bytes.fromhex(salt_hex)
    computed = _derive_key_bytes(password, salt)
    return hmac.compare_digest(computed, bytes.fromhex(expected_hash_hex))


def _build_fernet(password: str, salt: bytes) -> Fernet:
    """Construit une instance Fernet (AES-128-CBC + HMAC-SHA256) à la volée.

    Args:
        password: Mot de passe utilisé pour dériver la clé.
        salt: Sel binaire associé au fichier chiffré.

    Returns:
        Une instance ``Fernet`` prête à chiffrer ou déchiffrer.
    """
    # Fernet attend une clé de 32 octets encodée en base64 URL-safe.
    key = base64.urlsafe_b64encode(_derive_key_bytes(password, salt))
    return Fernet(key)


# ----------------------------------------------------------------------
# Sauvegarde et chargement chiffrés d'un journal
# ----------------------------------------------------------------------


def save_encrypted_journal(
    journal: Journal,
    filepath: Path | str,
    password: str,
    username: str = "default",
) -> None:
    """Sauvegarde un journal chiffré sur disque dans une enveloppe JSON.

    Chaque sauvegarde génère un nouveau sel aléatoire afin que deux écritures
    successives produisent des textes chiffrés différents.

    Args:
        journal: Instance de ``Journal`` à chiffrer.
        filepath: Chemin du fichier chiffré de destination.
        password: Mot de passe protégeant le fichier.
        username: Identifiant du propriétaire du journal.

    Raises:
        EmptyNameError: Si le nom d'utilisateur est vide.
        AuthenticationError: Si le mot de passe est vide.
        PersistenceError: Si l'écriture sur disque échoue.
    """
    clean_user = validate_name(username)
    salt = os.urandom(_SALT_SIZE)
    fernet = _build_fernet(password, salt)

    # Sérialisation JSON puis chiffrement authentifié avec Fernet.
    raw_json = json.dumps(journal.to_dict(), ensure_ascii=False).encode("utf-8")
    token = fernet.encrypt(raw_json).decode("ascii")

    # Enveloppe contenant les métadonnées publiques nécessaires au déchiffrement.
    envelope: dict[str, Any] = {
        "username": clean_user,
        "salt": salt.hex(),
        "iterations": _PBKDF2_ITERATIONS,
        "ciphertext": token,
    }
    target = Path(filepath)
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(envelope, indent=2), encoding="utf-8")
        logger.info("Journal chiffré sauvegardé pour « %s » dans %s.", clean_user, target)
    except OSError as error:
        logger.error("Échec de sauvegarde chiffrée (%s) : %s", target, error)
        raise PersistenceError(f"Impossible d'écrire le fichier chiffré : {error}") from error


def load_encrypted_journal(
    filepath: Path | str,
    password: str,
    expected_username: str | None = None,
) -> Journal:
    """Déchiffre et recharge un journal protégé par mot de passe.

    Args:
        filepath: Chemin du fichier chiffré.
        password: Mot de passe de déchiffrement.
        expected_username: Si fourni, vérifie que le fichier appartient bien
            à cet utilisateur.

    Returns:
        L'instance ``Journal`` reconstituée.

    Raises:
        AuthenticationError: Si le mot de passe ou l'utilisateur est invalide,
            ou si le jeton chiffré a été altéré.
        PersistenceError: Si le fichier est introuvable ou corrompu.
    """
    target = Path(filepath)
    try:
        envelope = json.loads(target.read_text(encoding="utf-8"))
    except OSError as error:
        raise PersistenceError(f"Impossible de lire le fichier chiffré : {error}") from error
    except json.JSONDecodeError as error:
        raise PersistenceError(f"Enveloppe chiffrée invalide ({target}) : {error}") from error

    if not isinstance(envelope, dict) or not {"salt", "ciphertext"} <= envelope.keys():
        raise PersistenceError(f"Structure de fichier chiffré invalide dans {target}.")

    # Contrôle optionnel du propriétaire pour isoler les profils utilisateurs.
    owner = envelope.get("username", "default")
    if expected_username is not None and owner != validate_name(expected_username):
        logger.error("Accès refusé sur %s pour l'utilisateur « %s ».", target, expected_username)
        raise AuthenticationError(
            f"Ce journal appartient à {owner!r}, pas à {expected_username!r}."
        )

    # Dérivation de la clé et vérification de l'intégrité HMAC par Fernet.
    try:
        salt = bytes.fromhex(envelope["salt"])
        fernet = _build_fernet(password, salt)
        decrypted = fernet.decrypt(envelope["ciphertext"].encode("ascii"))
    except (ValueError, InvalidToken) as error:
        logger.error("Échec d'authentification sur %s.", target)
        raise AuthenticationError("Mot de passe incorrect ou fichier altéré.") from error

    try:
        data = json.loads(decrypted.decode("utf-8"))
    except json.JSONDecodeError as error:
        raise PersistenceError(f"Contenu déchiffré corrompu dans {target} : {error}") from error

    logger.info("Journal déchiffré avec succès pour « %s » depuis %s.", owner, target)
    return Journal.from_dict(data)


# ----------------------------------------------------------------------
# Gestionnaire multi-utilisateurs
# ----------------------------------------------------------------------


class UserStore:
    """Gestionnaire multi-utilisateurs associant chaque profil à son journal chiffré.

    Conserve un registre ``users.json`` contenant uniquement l'identifiant,
    le sel, l'empreinte PBKDF2 et le nom du fichier chiffré de chaque
    utilisateur (jamais les mots de passe en clair).

    Attributes:
        base_dir: Répertoire racine où sont stockés le registre et les journaux.
        users_file: Chemin complet vers le fichier registre ``users.json``.
    """

    def __init__(self, base_dir: Path | str) -> None:
        """Initialise le répertoire multi-utilisateurs.

        Args:
            base_dir: Dossier contenant ``users.json`` et les journaux chiffrés.
        """
        self.base_dir: Path = Path(base_dir)
        self.users_file: Path = self.base_dir / "users.json"

    def _load_registry(self) -> dict[str, dict[str, str]]:
        """Charge le registre des utilisateurs depuis le disque.

        Returns:
            Un dictionnaire associant chaque identifiant utilisateur à ses
            métadonnées (``salt``, ``password_hash``, ``journal_file``).

        Raises:
            PersistenceError: Si le fichier ``users.json`` est illisible ou corrompu.
        """
        if not self.users_file.exists():
            return {}
        try:
            return json.loads(self.users_file.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as error:
            raise PersistenceError(f"Registre utilisateurs illisible : {error}") from error

    def _save_registry(self, registry: dict[str, dict[str, str]]) -> None:
        """Enregistre le registre des utilisateurs sur le disque.

        Args:
            registry: Dictionnaire complet des profils utilisateurs à écrire.

        Raises:
            PersistenceError: Si l'écriture sur disque échoue.
        """
        try:
            self.base_dir.mkdir(parents=True, exist_ok=True)
            self.users_file.write_text(json.dumps(registry, indent=2), encoding="utf-8")
        except OSError as error:
            raise PersistenceError(f"Impossible d'écrire users.json : {error}") from error

    def register_user(self, username: str, password: str, journal_name: str = "") -> Journal:
        """Crée un nouvel utilisateur et son journal chiffré initial.

        Args:
            username: Identifiant unique de l'utilisateur.
            password: Mot de passe choisi.
            journal_name: Titre du journal (par défaut ``"Journal de <username>"``).

        Returns:
            Le nouveau ``Journal`` créé et sauvegardé.

        Raises:
            EmptyNameError: Si le nom d'utilisateur est vide.
            AuthenticationError: Si l'identifiant est invalide ou déjà pris,
                ou si le mot de passe fait moins de ``MIN_PASSWORD_LENGTH``
                caractères.
        """
        clean_user = validate_username(username)
        if not isinstance(password, str) or len(password) < MIN_PASSWORD_LENGTH:
            raise AuthenticationError(
                f"Le mot de passe doit contenir au moins {MIN_PASSWORD_LENGTH} caractères."
            )
        registry = self._load_registry()
        if clean_user in registry:
            raise AuthenticationError(f"L'utilisateur {clean_user!r} existe déjà.")

        salt_hex, pwd_hash = hash_password(password)
        filename = f"{clean_user}.bujo.enc"
        journal = Journal(journal_name or f"Journal de {clean_user}")
        save_encrypted_journal(journal, self.base_dir / filename, password, username=clean_user)

        registry[clean_user] = {
            "salt": salt_hex,
            "password_hash": pwd_hash,
            "journal_file": filename,
        }
        self._save_registry(registry)
        logger.info("Nouvel utilisateur enregistré : « %s ».", clean_user)
        return journal

    def authenticate(self, username: str, password: str) -> Journal:
        """Authentifie un utilisateur et charge son journal chiffré.

        Args:
            username: Identifiant de l'utilisateur.
            password: Mot de passe saisi.

        Returns:
            Le ``Journal`` déchiffré de l'utilisateur.

        Raises:
            EmptyNameError: Si le nom d'utilisateur est vide.
            AuthenticationError: Si l'utilisateur est inconnu ou le mot de
                passe invalide.
            PersistenceError: Si le registre ou le journal est illisible.
        """
        clean_user, profile = self._check_credentials(username, password)
        return load_encrypted_journal(
            self._journal_path(profile), password, expected_username=clean_user
        )

    def save_user_journal(self, username: str, password: str, journal: Journal) -> None:
        """Chiffre et sauvegarde le journal d'un utilisateur inscrit.

        Le mot de passe est vérifié avant l'écriture : un journal ne peut
        donc jamais être chiffré avec un autre mot de passe que celui du
        compte (il deviendrait illisible).

        Args:
            username: Identifiant de l'utilisateur.
            password: Mot de passe du compte.
            journal: Journal à sauvegarder.

        Raises:
            EmptyNameError: Si le nom d'utilisateur est vide.
            AuthenticationError: Si l'utilisateur est inconnu ou le mot de
                passe invalide.
            PersistenceError: Si le registre est illisible ou si l'écriture
                échoue.
        """
        clean_user, profile = self._check_credentials(username, password)
        save_encrypted_journal(
            journal, self._journal_path(profile), password, username=clean_user
        )

    def _check_credentials(
        self, username: str, password: str
    ) -> tuple[str, dict[str, str]]:
        """Vérifie un couple identifiant / mot de passe.

        Args:
            username: Identifiant saisi.
            password: Mot de passe saisi.

        Returns:
            L'identifiant nettoyé et le profil enregistré dans le registre.

        Raises:
            EmptyNameError: Si le nom d'utilisateur est vide.
            AuthenticationError: Si l'identifiant est invalide ou inconnu, ou
                si le mot de passe est incorrect.
            PersistenceError: Si le registre est illisible.
        """
        clean_user = validate_name(username)
        registry = self._load_registry()
        profile = registry.get(clean_user)
        if profile is None or not verify_password(
            password, profile["salt"], profile["password_hash"]
        ):
            logger.error("Tentative de connexion échouée pour « %s ».", clean_user)
            raise AuthenticationError("Identifiant ou mot de passe incorrect.")
        return clean_user, profile

    def _journal_path(self, profile: dict[str, str]) -> Path:
        """Donne le chemin du journal chiffré d'un profil.

        Args:
            profile: Profil lu dans le registre.

        Returns:
            Le chemin du fichier, toujours situé dans ``base_dir``.

        Raises:
            PersistenceError: Si le nom de fichier enregistré sort du dossier
                des utilisateurs (registre modifié à la main).
        """
        filename = profile.get("journal_file", "")
        if filename in ("", ".", "..") or Path(filename).name != filename:
            raise PersistenceError(f"Nom de fichier de journal invalide : {filename!r}.")
        return self.base_dir / filename
