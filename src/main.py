import argparse
import os
import yaml

from modules.crypto import operations
from modules.crypto.safe import Safe
from modules.crypto.key import Key
from modules.config.config import Config
from modules.crypto.key_manager import KeyManager

from colorama import Fore, Style


# For development purpose currently working with 2 global keys.

"""
To do:
    1. [+] Implement initialization.
    2. [+] Verifying the record exists.
    3. [+] Moving keys into Keyring.
    4. [ ] Face recognition PoC.
    5. [+] Implement random password generator.
    6. [+] Remove dek and kek paths from config yaml
    7. [+] DEK Encrypted format
"""

def run(args):
    # key_manager = KeyManager(DEV_KEK_PATH, DEV_DEK_PATH)


    with open('data/config.yaml', 'r') as f:
        config = yaml.safe_load(f)
        f.close()

    if args.generate:

        key_manager = KeyManager(service=args.service, username=args.username)

        key_manager.create_key()

    # else:
    #     if os.path.exists(DEV_KEK_PATH):
    #         key_manager.load_kek()

        key_manager = KeyManager(service=args.service, username=args.username)

        key_manager.load_kek()
        key_manager.create_key(key_manager.get_kek())

    # else:
    #     if os.path.exists(DEV_DEK_PATH):
    #         key_manager.load_dek()

    # print(key_manager)

    """Getting Keyring Keys"""
#
#     if args.username is not None and args.service is not None:
#         print(Fore.BLUE, "Retrieving keys from keyring", Style.RESET_ALL)
#         key_manager = KeyManager(service=args.service, username=args.username)
#         # Getting KEK
#         key_manager.retrieve_key()
#
#         # Getting DEK
#         key_manager.retrieve_key(key_manager.get_kek())



    safes = []

    for s in config.safe_paths:
        safes.append(Safe(s, service=args.service, username=args.username))

    safes[0].list_files(safes[0].path)

    # print(safes[0])

    if args.encrypt:
        safes[0].encrypt_safe()

    if args.decrypt:
        safes[0].decrypt_safe()

if __name__ == '__main__':
    argument_parser = argparse.ArgumentParser(prog="ICK - Projekt")
    # argument_parser.add_argument("--generate-kek", '-gk', action='store_true', required = False, help='Generate KEK.')
    # argument_parser.add_argument("--generate-dek", '-gd', action='store_true', required = False, help='Generate DEK.')
    argument_parser.add_argument("--generate", "-g", action="store_true", required=False, help="Generating a pair of keys")

    argument_parser.add_argument("--encrypt", "-e", action="store_true", required=False, help='Encrypt')
    argument_parser.add_argument("--decrypt", "-d", action="store_true", required=False, help='Decrypt')

    argument_parser.add_argument("--service", "-s", type=str, required=True, help="Keyring required")

    argument_parser.add_argument("--username", "-u", type=str, required=True, help="Keyring required")

    args = argument_parser.parse_args()

    run(args)
