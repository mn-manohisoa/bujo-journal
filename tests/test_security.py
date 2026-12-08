"""Tests unitaires pour l'authentification multi-utilisateurs et le chiffrement."""

import base64
import json
import os
from pathlib import Path

import pytest
from cryptography.fernet import Fernet

from bujo.exceptions import AuthenticationError, EmptyNameError, PersistenceError
from bujo.journal import Journal
from bujo.security import (
    MIN_PASSWORD_LENGTH,
    UserStore,
    _derive_key_bytes,
    hash_password,
    load_encrypted_journal,
    save_encrypted_journal,
    validate_username,
    verify_password,
)


def test_hash_and_verify_password() -> None:
    """Vérifie le hachage PBKDF2 avec sel et la comparaison en temps constant."""
    salt_hex, pwd_hash = hash_password("Secret123!")
    assert len(salt_hex) == 32
    assert len(pwd_hash) == 64
    assert verify_password("Secret123!", salt_hex, pwd_hash) is True
    assert verify_password("MauvaisMdp", salt_hex, pwd_hash) is False
    assert verify_password("", salt_hex, pwd_hash) is False


def test_hash_password_empty_raises() -> None:
    """Refuse un mot de passe vide lors du hachage."""
    with pytest.raises(AuthenticationError):
        hash_password("")


def test_save_and_load_encrypted_journal(tmp_path: Path) -> None:
    """Vérifie le chiffrement Fernet et le déchiffrement complet d'un journal."""
    journal = Journal(title="Journal Secret")
    task = journal.add_task("Préparer la soutenance")
    target = tmp_path / "alice.bujo.enc"

    save_encrypted_journal(journal, target, "MotDePasseFort!", username="alice")
    raw_content = target.read_text(encoding="utf-8")
    assert "Préparer la soutenance" not in raw_content

    loaded = load_encrypted_journal(target, "MotDePasseFort!", expected_username="alice")
    assert loaded.title == "Journal Secret"
    assert loaded.get_entry(task.entry_id).name == "Préparer la soutenance"


def test_load_encrypted_journal_errors(tmp_path: Path) -> None:
    """Vérifie les erreurs de mot de passe, utilisateur, altération ou fichier absent."""
    journal = Journal(title="Test")
    target = tmp_path / "bob.bujo.enc"
    save_encrypted_journal(journal, target, "BonMdp", username="bob")

    with pytest.raises(AuthenticationError):
        load_encrypted_journal(target, "FauxMdp")

    with pytest.raises(AuthenticationError):
        load_encrypted_journal(target, "BonMdp", expected_username="alice")

    with pytest.raises(PersistenceError):
        load_encrypted_journal(tmp_path / "inexistant.enc", "BonMdp")

    bad_json = tmp_path / "corrompu.enc"
    bad_json.write_text("{invalide", encoding="utf-8")
    with pytest.raises(PersistenceError):
        load_encrypted_journal(bad_json, "BonMdp")

    bad_struct = tmp_path / "incomplet.enc"
    bad_struct.write_text('{"username": "bob"}', encoding="utf-8")
    with pytest.raises(PersistenceError):
        load_encrypted_journal(bad_struct, "BonMdp")

    # Cas d'un jeton Fernet valide mais contenant un JSON interne corrompu
    salt = os.urandom(16)
    key = base64.urlsafe_b64encode(_derive_key_bytes("BonMdp", salt))
    bad_inner = Fernet(key).encrypt(b"{json_interne_invalide").decode("ascii")
    corrupted_inner = tmp_path / "inner_corrompu.enc"
    corrupted_inner.write_text(
        f'{{"username": "bob", "salt": "{salt.hex()}", "ciphertext": "{bad_inner}"}}',
        encoding="utf-8",
    )
    with pytest.raises(PersistenceError):
        load_encrypted_journal(corrupted_inner, "BonMdp")


def test_save_encrypted_journal_os_error(tmp_path: Path) -> None:
    """Vérifie la levée de PersistenceError si le chemin cible est un dossier."""
    journal = Journal(title="Test")
    with pytest.raises(PersistenceError):
        save_encrypted_journal(journal, tmp_path, "BonMdp", username="bob")


def test_user_store_multi_users(tmp_path: Path) -> None:
    """Vérifie l'isolation et l'authentification de plusieurs utilisateurs."""
    store = UserStore(tmp_path / "users_data")

    alice_journal = store.register_user("alice", "PassAlice1")
    t_alice = alice_journal.add_task("Tâche privée d'Alice")
    save_encrypted_journal(
        alice_journal, tmp_path / "users_data" / "alice.bujo.enc", "PassAlice1", "alice"
    )

    bob_journal = store.register_user("bob", "PassBob2", journal_name="Carnet de Bob")
    assert bob_journal.title == "Carnet de Bob"

    with pytest.raises(AuthenticationError):
        store.register_user("alice", "AutrePass")

    with pytest.raises(EmptyNameError):
        store.register_user("   ", "PassValide")

    with pytest.raises(AuthenticationError):
        store.authenticate("alice", "MauvaisPass")

    with pytest.raises(AuthenticationError):
        store.authenticate("inconnu", "PassValide")

    restored_alice = store.authenticate("alice", "PassAlice1")
    assert restored_alice.get_entry(t_alice.entry_id).name == "Tâche privée d'Alice"


def test_user_store_registry_errors(tmp_path: Path) -> None:
    """Vérifie la gestion d'un fichier users.json corrompu ou non accessible."""
    store = UserStore(tmp_path / "broken")
    store.base_dir.mkdir(parents=True)
    store.users_file.write_text("{json_casse", encoding="utf-8")

    with pytest.raises(PersistenceError):
        store.authenticate("alice", "Pass123")

    # Cas où users.json est un dossier (provoque OSError à l'écriture du registre)
    unwritable_store = UserStore(tmp_path / "unwritable")
    unwritable_store.users_file.mkdir(parents=True)
    with pytest.raises(PersistenceError):
        unwritable_store.register_user("charlie", "PassCharlie1")


@pytest.mark.parametrize(
    "username",
    ["../dehors", "a/b", "a\b", "élodie", "avec espace", "a" * 33, ".."],
)
def test_register_rejects_unsafe_usernames(tmp_path: Path, username: str) -> None:
    """Refuse un identifiant qui pourrait écrire hors du dossier des utilisateurs."""
    store = UserStore(tmp_path / "store")
    with pytest.raises(AuthenticationError):
        store.register_user(username, "PassValide1")
    assert not any(tmp_path.rglob("*.bujo.enc"))


@pytest.mark.parametrize("username", ["alice", "Bob_2", "jean-paul", "a" * 32])
def test_validate_username_accepts_simple_names(username: str) -> None:
    """Accepte les identifiants simples, nettoyés de leurs espaces."""
    assert validate_username(f"  {username} ") == username


def test_register_rejects_short_password(tmp_path: Path) -> None:
    """Refuse un mot de passe plus court que la longueur minimale."""
    store = UserStore(tmp_path)
    with pytest.raises(AuthenticationError):
        store.register_user("alice", "a" * (MIN_PASSWORD_LENGTH - 1))
    assert not store.users_file.exists()


def test_save_user_journal_round_trip(tmp_path: Path) -> None:
    """Sauvegarde le journal d'un compte puis le retrouve à la connexion."""
    store = UserStore(tmp_path)
    journal = store.register_user("alice", "PassAlice1")
    task = journal.add_task("Réviser")
    store.save_user_journal("alice", "PassAlice1", journal)

    restored = store.authenticate("alice", "PassAlice1")
    assert restored.get_entry(task.entry_id).name == "Réviser"


def test_save_user_journal_checks_password(tmp_path: Path) -> None:
    """Refuse de chiffrer un journal avec un autre mot de passe que le sien."""
    store = UserStore(tmp_path)
    journal = store.register_user("alice", "PassAlice1")
    journal.add_task("Secret")
    with pytest.raises(AuthenticationError):
        store.save_user_journal("alice", "MauvaisPass", journal)
    assert store.authenticate("alice", "PassAlice1").entries == {}


def test_registry_with_unsafe_journal_file(tmp_path: Path) -> None:
    """Refuse un registre modifié dont le fichier de journal sort du dossier."""
    store = UserStore(tmp_path / "store")
    store.register_user("alice", "PassAlice1")
    registry = json.loads(store.users_file.read_text(encoding="utf-8"))
    registry["alice"]["journal_file"] = "../vol.bujo.enc"
    store.users_file.write_text(json.dumps(registry), encoding="utf-8")

    with pytest.raises(PersistenceError):
        store.authenticate("alice", "PassAlice1")
