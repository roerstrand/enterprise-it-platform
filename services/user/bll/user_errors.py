class UserNotFound(Exception):
    def __init__(self, user_id: int):
        super().__init__(f"User {user_id} not found")

class EmailAlreadyRegistered(Exception):
    def __init__(self, email: str):
        super().__init__(f"Email '{email}' is already registered")

class InvalidCredentials(Exception):
    def __init__(self):
        super().__init__("Invalid email or password")

class InvalidRole(Exception):
    def __init__(self, role: str, valid_roles: tuple[str, ...]):
        super().__init__(f"Invalid role '{role}', must be one of {valid_roles}")

class AdminRequired(Exception):
    def __init__(self):
        super().__init__("A valid admin token is required to change roles")
