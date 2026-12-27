class ConfigurationItemNotFound(Exception):
    def __init__(self, ci_id: int):
        super().__init__(f"CI {ci_id} not found")
