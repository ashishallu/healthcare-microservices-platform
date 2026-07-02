class AppointmentNotFoundError(Exception):
    def __init__(self, appointment_id):
        self.appointment_id = appointment_id
        super().__init__(f"Appointment '{appointment_id}' not found")


class PatientNotFoundForBookingError(Exception):
    def __init__(self, patient_id):
        self.patient_id = patient_id
        super().__init__(f"Patient '{patient_id}' does not exist — cannot book an appointment")


class PatientServiceUnavailableError(Exception):
    def __init__(self):
        super().__init__("Patient Records Service is unreachable")


class DoctorDoubleBookedError(Exception):
    def __init__(self, doctor_name, scheduled_at):
        self.doctor_name = doctor_name
        self.scheduled_at = scheduled_at
        super().__init__(
            f"Dr. {doctor_name} already has a different patient booked at {scheduled_at}"
        )


class PatientDoubleBookedError(Exception):
    def __init__(self, patient_id, scheduled_at):
        self.patient_id = patient_id
        self.scheduled_at = scheduled_at
        super().__init__(
            f"This patient already has a different appointment booked at {scheduled_at}"
        )
