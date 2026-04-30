from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorCollection
from pymongo.read_preferences import ReadPreference
from pymongo.write_concern import WriteConcern


class Mongo:
    def __init__(
        self,
        uri: str,
        database: str,
    ) -> None:
        self._client = AsyncIOMotorClient(
            uri,
            uuidRepresentation="standard",
            maxPoolSize=100,
            minPoolSize=10,
            serverSelectionTimeoutMS=5000,
            connectTimeoutMS=5000,
        )

        self.db = self._client.get_database(
            database,
            read_preference=ReadPreference.PRIMARY,
            write_concern=WriteConcern(w="majority"),
        )

    def collection(self, name: str) -> AsyncIOMotorCollection:
        return self.db.get_collection(name)

    async def close(self) -> None:
        self._client.close()
