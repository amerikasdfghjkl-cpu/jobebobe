import logging

from colorama import Fore, Style, init

init(autoreset=True)

class CustomFormatter(logging.Formatter):
    formats = {
        logging.DEBUG: Fore.BLUE + "[{levelname}] {asctime} | " + Style.RESET_ALL + "{message}",
        logging.INFO: Fore.GREEN + "[{levelname}] {asctime} | " + Style.RESET_ALL + "{message}",
        logging.WARNING: Fore.YELLOW + "[{levelname}] {asctime} | " + Style.RESET_ALL + "{message}",
        logging.ERROR: Fore.RED + "[{levelname}] {asctime} | " + Style.RESET_ALL + "{message}",
        logging.CRITICAL: Fore.RED + Style.BRIGHT + "[{levelname}] {asctime} | " + Style.RESET_ALL + "{message}",
    }

    def format(self, record):
        log_fmt = self.formats.get(record.levelno)
        formatter = logging.Formatter(log_fmt, style="{", datefmt="%H:%M:%S")
        return formatter.format(record)


def setup_logger(name: str = "bot") -> logging.Logger:
    logger = logging.getLogger(name)
    logger.setLevel(logging.DEBUG)

    handler = logging.StreamHandler()
    handler.setFormatter(CustomFormatter())

    logger.addHandler(handler)
    return logger
