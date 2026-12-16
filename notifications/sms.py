"""Envoi de SMS : une interface, une seule implémentation en V1 (la console)."""
import logging

journal = logging.getLogger('wewapass.sms')


class EnvoyeurSMS:
    def envoyer(self, telephone, message):
        raise NotImplementedError


class EnvoyeurConsole(EnvoyeurSMS):
    """Écrit le SMS à la place de l'envoyer. Le vrai fournisseur se branchera ici sans toucher au reste."""
    def __init__(self, sortie=None):
        self.sortie = sortie
        self.envoyes = []

    def envoyer(self, telephone, message):
        self.envoyes.append((telephone, message))
        ligne = f'SMS à {telephone} : {message}'
        if self.sortie:
            self.sortie.write(ligne)
        else:
            journal.info(ligne)
