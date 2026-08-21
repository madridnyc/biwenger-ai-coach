from app.providers.exceptions import ProviderError


class FailingBiwengerProvider:
    def fetch_data(self):
        raise ProviderError(
            "No se pudieron obtener los datos de Biwenger."
        )