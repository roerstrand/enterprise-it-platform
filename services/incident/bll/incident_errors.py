class IncidentNotFound(Exception):
    def __init__(self, incident_id: int):
        super().__init__(f"Incident {incident_id} not found")

class InvalidSuggestedSeverity(Exception):
    pass

class AssigneeNotFound(Exception):
    def __init__(self, user_id: int):
        super().__init__(f"User {user_id} not found")

class AssigneeLookupUnavailable(Exception):
    def __init__(self):
        super().__init__("User service is down, cannot validate assignee")
