class PatientAlreadyExistsError(Exception):
    def __init__(self, email: str):
        self.email = email
        super().__init__(f"A patient with email '{email}' already exists")


class PatientNotFoundError(Exception):
    def __init__(self, patient_id):
        self.patient_id = patient_id
        super().__init__(f"Patient '{patient_id}' not found")
