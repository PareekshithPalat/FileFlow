from app import FileFlowApp
from utils.config import CONFIG_DIR


def main():
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    FileFlowApp().run()


if __name__ == "__main__":
    main()
