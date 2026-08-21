from app.schemas.coach_plan import CoachPlanResponse


class CoachPlanCache:
    """
    Caché temporal en memoria para almacenar el último plan
    calculado de cada miembro de liga.

    Más adelante podrá sustituirse por Redis sin modificar
    el resto del motor de planificación.
    """

    _plans: dict[int, CoachPlanResponse] = {}

    @classmethod
    def get(
        cls,
        league_member_id: int,
    ) -> CoachPlanResponse | None:
        return cls._plans.get(league_member_id)

    @classmethod
    def set(
        cls,
        plan: CoachPlanResponse,
    ) -> None:
        cls._plans[plan.league_member_id] = plan

    @classmethod
    def delete(
        cls,
        league_member_id: int,
    ) -> None:
        cls._plans.pop(
            league_member_id,
            None,
        )

    @classmethod
    def clear(cls) -> None:
        cls._plans.clear()

    @classmethod
    def get_all(
        cls,
    ) -> list[CoachPlanResponse]:
        return list(cls._plans.values())