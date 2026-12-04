"""Authentification multi-utilisateurs et chiffrement des journaux Bullet Journal.

Idée principale : chaque utilisateur possède un sel aléatoire unique et une
empreinte dérivée par ``PBKDF2-HMAC-SHA256`` (600 000 itérations). La clé de
chiffrement symétrique (``Fernet``) est dérivée à la volée depuis le mot de
passe : elle n'est jamais enregistrée sur disque.

Example:
    Enregistrement d'un utilisateur et rechargement de son journal chiffré::

        from bujo.security import UserStore, save_encrypted_journal

        store = UserStore("./donnees_utilisateurs")
        journal = store.register_user("alice", "MotDePasseFort!")
        journal.add_task("Préparer la soutenance")
        save_encrypted_journal(
            journal,
            "./donnees_utilisateurs/alice.bujo.enc",
            "MotDePasseFort!",
            username="alice",
        )
        restored = store.authenticate("alice", "MotDePasseFort!")
"""