from Data import load_lazy, Dataset
from UI import select_file, explore


def main():
    file_path = select_file()
    if not file_path:
        return
    explore(Dataset(load_lazy(file_path)))


if __name__ == "__main__":
    main()