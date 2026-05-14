from abc import ABC, abstractmethod


class FileServiceInterface(ABC):
    @abstractmethod
    def save_inventory_backup(self, products):
        raise NotImplementedError

    @abstractmethod
    def export_csv(self, file_path, rows, fieldnames):
        raise NotImplementedError

    @abstractmethod
    def export_pdf(self, file_path, title, rows, fieldnames, column_labels):
        raise NotImplementedError
