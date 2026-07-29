from app.providers.base import (
    CompetitionData,
    PlayerData,
    ProviderData,
    TeamData,
)


class MockBiwengerProvider:
    def fetch_data(self) -> ProviderData:
        return ProviderData(
            competition=CompetitionData(
                name="LaLiga EA Sports",
                country="España",
                season="2026/2027",
            ),
            teams=[
                TeamData(
                    external_id=101,
                    name="Rayo Vallecano",
                    short_name="RAY",
                    country="España",
                    logo_url=None,
                ),
                TeamData(
                    external_id=102,
                    name="Real Madrid",
                    short_name="RMA",
                    country="España",
                    logo_url=None,
                ),
            ],
            players=[
                PlayerData(
                    external_id=1001,
                    name="Augusto Batalla",
                    team_external_id=101,
                    position="goalkeeper",
                    price=4_500_000,
                    points=118,
                    average_points=5.4,
                    injured=False,
                    status="ok",
                ),
                PlayerData(
                    external_id=1002,
                    name="Isi Palazón",
                    team_external_id=101,
                    position="midfielder",
                    price=8_200_000,
                    points=146,
                    average_points=6.1,
                    injured=False,
                    status="ok",
                ),
                PlayerData(
                    external_id=1003,
                    name="Kylian Mbappé",
                    team_external_id=102,
                    position="forward",
                    price=24_000_000,
                    points=210,
                    average_points=8.4,
                    injured=False,
                    status="ok",
                ),
                PlayerData(
                    external_id=1004,
                    name="Jude Bellingham",
                    team_external_id=102,
                    position="midfielder",
                    price=20_500_000,
                    points=185,
                    average_points=7.6,
                    injured=False,
                    status="ok",
                ),
            ],
        )