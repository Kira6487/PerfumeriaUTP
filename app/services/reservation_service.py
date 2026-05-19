from app.repositories import ReservationRepository


class ReservationService:
    def __init__(self, reservations=None):
        self.reservations = reservations or ReservationRepository()

    def create_reservation(self, user_id, product_id, quantity, planning_date):
        if product_id is None:
            raise ValueError("Selecciona un producto válido.")
        return self.reservations.create(
            user_id,
            [{"product_id": product_id, "quantity": quantity}],
            planning_date,
        )

    def reservations_for_user(self, user_id):
        return self.reservations.list_by_user(user_id)

    def open_reservations(self):
        return self.reservations.list_by_status(ReservationRepository.OPEN)

    def approved_reservations(self):
        return self.reservations.list_by_status(ReservationRepository.APPROVED)

    def all_reservations(self):
        return self.reservations.list_by_status()

    def approve(self, reserv_id):
        self.reservations.approve(reserv_id)

    def cancel(self, reserv_id):
        self.reservations.cancel(reserv_id)
