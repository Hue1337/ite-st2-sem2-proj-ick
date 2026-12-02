import os, keyring, base64

from modules.crypto import operations

from colorama import Fore, Style
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

class Key:
    def __init__(self, service, username):
        self._key = b''
        self._service = service
        self._username = username
        # self._key_path = path
        # self.load_key()

    def __str__(self):
        return str(self._key)

    def __repr__(self):
        return f"Service: {self._service}; Username: {self._username}"

    def load_key(self, kek = None):
        # with open(self._key_path, "rb") as f:
        #     self._key = f.read()
        #     f.close()
        if kek is None:
            # KEK
            # print("Loading key while kek is None")
            # print(f"S: {self._service}, U: {self._username}")
            self._key = keyring.get_password(service_name=self._service, username=self._username)
            self._key = base64.b64decode(self._key)

        else:
            # DEK
            self._key = keyring.get_password(service_name=self._service, username=self._username)

            ciphertext = base64.b64decode(self._key)
            # print(f"Key type: {type(kek)}\nKek value: {kek}")
            self._key = operations.decrypt(ciphertext=ciphertext, key=kek)

    @staticmethod
    def gen_key(bytes = 32):
        return os.urandom(bytes)

    """Getters and Setters"""

    def get_key(self):
        return self._key

    def get_username(self):
        return self._username

    def get_service(self):
        return self._service

    def set_username(self, username):
        self._username = username

    def set_service(self, service):
        self._service = service

    def set_key(self, value):
        self._key = value

#     def get_path(self):
#         return self._key_path
#
#     def set_key(self, bytestream):
#         self._key = bytestream
#
#     def set_path(self, path):
#         self._key_path = path
