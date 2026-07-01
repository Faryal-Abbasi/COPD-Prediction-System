"""
MongoDB connection and database setup using Motor (async driver)
Falls back to mock database if MongoDB is unavailable
"""
from motor.motor_asyncio import AsyncIOMotorClient
from app.config import settings
from app.mock_db import mock_db

client: AsyncIOMotorClient = None
db = None
use_mock_db = False  # Flag to track if we're using mock DB


async def connect_to_mongodb():
    """Connect to MongoDB on app startup."""
    global client, db, use_mock_db
    try:
        # Connect with SSL verification disabled for development
        client = AsyncIOMotorClient(
            settings.MONGODB_URL,
            tlsAllowInvalidCertificates=True,
            tlsAllowInvalidHostnames=True,
            serverSelectionTimeoutMS=5000,
            connectTimeoutMS=5000
        )
        db = client[settings.DATABASE_NAME]
        
        # Test connection
        await client.admin.command('ping')

        # Create indexes
        await db.users.create_index("email", unique=True)
        await db.assessments.create_index("user_id")
        await db.assessments.create_index("created_at")
        await db.reports.create_index("user_id")
        await db.reports.create_index("assessment_id")

        print(f"[OK] Connected to MongoDB: {settings.DATABASE_NAME}")
        use_mock_db = False
    except Exception as e:
        print(f"[WARN] MongoDB Connection Error: {str(e)[:100]}")
        print("[WARN] Using in-memory mock database for development")
        print("[WARN] Data will NOT persist between server restarts")
        use_mock_db = True
        db = None  # Discard the unusable Motor handle so get_database() returns the mock wrapper


async def close_mongodb_connection():
    """Close MongoDB connection on app shutdown."""
    global client
    if client:
        client.close()
        print("MongoDB connection closed")


class DatabaseWrapper:
    """Wrapper that works with both MongoDB and Mock DB"""
    
    def __init__(self, mongo_db, mock_db_instance, use_mock):
        self.mongo_db = mongo_db
        self.mock_db = mock_db_instance
        self.use_mock = use_mock
        self.users = UserCollection(mongo_db, mock_db_instance) if mongo_db else MockUserCollection(mock_db_instance)
        self.assessments = AssessmentsCollection(mongo_db, mock_db_instance) if mongo_db else MockAssessmentsCollection()
        self.reports = ReportsCollection(mongo_db, mock_db_instance) if mongo_db else MockReportsCollection()


class UserCollection:
    """MongoDB users collection wrapper"""
    def __init__(self, mongo_db, mock_db_instance):
        self.mongo_collection = mongo_db.users
        self.mock_db = mock_db_instance
        
    async def find_one(self, query):
        try:
            return await self.mongo_collection.find_one(query)
        except:
            # Fallback to mock
            if "email" in query:
                return self.mock_db.find_user_by_email(query["email"])
            return None
            
    async def insert_one(self, doc):
        try:
            return await self.mongo_collection.insert_one(doc)
        except:
            # Fallback to mock
            user_id = self.mock_db.add_user(doc.get("email"), doc)
            class Result:
                inserted_id = user_id
            return Result()
            
    async def create_index(self, *args, **kwargs):
        try:
            return await self.mongo_collection.create_index(*args, **kwargs)
        except:
            pass


class MockUserCollection:
    """Mock users collection for development"""
    def __init__(self, mock_db_instance):
        self.mock_db = mock_db_instance

    async def find_one(self, query):
        if "email" in query:
            return self.mock_db.find_user_by_email(query["email"])
        if "_id" in query:
            return self.mock_db.find_user_by_id(str(query["_id"]))
        return None

    async def insert_one(self, doc):
        user_id = self.mock_db.add_user(doc.get("email"), doc)
        class Result:
            inserted_id = user_id
        return Result()

    async def update_one(self, query, update):
        user_id = str(query.get("_id")) if "_id" in query else None
        if user_id is None:
            return None
        update_fields = update.get("$set", update)
        return self.mock_db.update_user(user_id, update_fields)

    async def create_index(self, *args, **kwargs):
        pass


class AssessmentsCollection:
    """MongoDB assessments collection wrapper"""
    def __init__(self, mongo_db, mock_db_instance):
        self.mongo_collection = mongo_db.assessments
        
    async def create_index(self, *args, **kwargs):
        try:
            return await self.mongo_collection.create_index(*args, **kwargs)
        except:
            pass


class _MockCursor:
    """Async cursor mimicking Motor's chainable cursor for in-memory docs."""
    def __init__(self, docs):
        self._docs = list(docs)

    def sort(self, key, direction=1):
        self._docs.sort(key=lambda d: d.get(key), reverse=(direction == -1))
        return self

    def skip(self, n):
        self._docs = self._docs[n:]
        return self

    def limit(self, n):
        self._docs = self._docs[:n]
        return self

    def __aiter__(self):
        self._iter = iter(self._docs)
        return self

    async def __anext__(self):
        try:
            return next(self._iter)
        except StopIteration:
            raise StopAsyncIteration


def _doc_matches(doc, query):
    """Naive query matcher: exact field equality, with str-based _id comparison."""
    for k, v in query.items():
        doc_val = doc.get(k)
        if k == "_id":
            if str(doc_val) != str(v):
                return False
        elif doc_val != v:
            return False
    return True


class _MockDocCollection:
    """Generic mock collection backed by a dict on mock_db (assessments/reports)."""
    def __init__(self, store):
        self._store = store  # dict keyed by str(_id)

    async def insert_one(self, doc):
        from bson.objectid import ObjectId
        new_id = str(ObjectId())
        doc["_id"] = new_id
        self._store[new_id] = doc
        class Result:
            inserted_id = new_id
        return Result()

    async def find_one(self, query):
        for doc in self._store.values():
            if _doc_matches(doc, query):
                return doc
        return None

    def find(self, query):
        matches = [d for d in self._store.values() if _doc_matches(d, query)]
        return _MockCursor(matches)

    async def count_documents(self, query):
        return sum(1 for d in self._store.values() if _doc_matches(d, query))

    async def delete_one(self, query):
        for key, doc in list(self._store.items()):
            if _doc_matches(doc, query):
                del self._store[key]
                class Result:
                    deleted_count = 1
                return Result()
        class Result:
            deleted_count = 0
        return Result()

    async def update_one(self, query, update):
        for doc in self._store.values():
            if _doc_matches(doc, query):
                doc.update(update.get("$set", update))
                return doc
        return None

    async def create_index(self, *args, **kwargs):
        pass


class MockAssessmentsCollection(_MockDocCollection):
    def __init__(self):
        super().__init__(mock_db.assessments)


class ReportsCollection:
    """MongoDB reports collection wrapper"""
    def __init__(self, mongo_db, mock_db_instance):
        self.mongo_collection = mongo_db.reports

    async def create_index(self, *args, **kwargs):
        try:
            return await self.mongo_collection.create_index(*args, **kwargs)
        except:
            pass


class MockReportsCollection(_MockDocCollection):
    def __init__(self):
        super().__init__(mock_db.reports)


def get_database():
    """Get database instance (MongoDB or Mock)"""
    global db, use_mock_db
    if use_mock_db:
        if db is None:
            db = DatabaseWrapper(None, mock_db, True)
        return db
    return db
