import keyring, base64

from modules.crypto import operations
from modules.crypto.key import Key

from colorama import Fore, Style

class KeyManager:
    def __init__(self, service, username):
        self.service = service
        self.username = username

        self.kek = Key(service=service, username=username)

        self.dek = Key(service=service, username="dek_" + username)


    def __str__(self):
        return f"KEK: {self.kek}\n\nDEK: {self.dek}"

    def load_kek(self):
        self.kek.load_key()
        print(f"Loaded KEK: {self.kek}")

    def load_dek(self, kek):
        if kek is None:
            print(Fore.RED, "[-] Kek required for decryption is None...", Style.RESET_ALL)
            # self.dek.set_key(None) # po co to jak przy __init__ jest := b''
        else:
            self.dek.load_key(kek)
            print("Loaded DEK:", self.dek)

    def create_key(self, kek = None):
        """PoC Key Initialization"""
        if kek is None:
            # Create KEK
            password = Key.gen_key()
            print(Fore.GREEN, f"Generated kek: {password}", Style.RESET_ALL)

            password = base64.b64encode(password).decode('ascii')

            keyring.set_password(service_name=self.kek.get_service(), username=self.kek.get_username(), password=password)

        else:
            # Create DEK
            password = Key.gen_key()
            print(Fore.YELLOW, f"Generated decrypted dek: {password}", Style.RESET_ALL)
            password = operations.encrypt(bytestream=password, key=kek)
            print(Fore.YELLOW, f"Generated encrypted dek: {password}", Style.RESET_ALL)

            password = base64.b64encode(password).decode('ascii')

            keyring.set_password(service_name=self.dek.get_service(), username=self.dek.get_username(), password=password)


    def retrieve_key(self, kek = None):
        if kek is None:
            self.load_kek()
        else:
            self.load_dek(kek)
        # return keyring.get_password(service_name=service_name, username=username)

    def decrypt(self, path, key):
        """ Decrypt a key """
        with open(path, "rb") as f:
            ciphertext = f.read()
            bytestream = operations.decrypt(ciphertext, key)
            f.close()

        return bytestream

    def encrypt(self):
        """ Encrypt a key """
        pass

    """Getters and Setters"""
    def get_dek(self):
        return self.dek.get_key()

    def get_kek(self):
        return self.kek.get_key()
