"""
Mock in-memory database for development when MongoDB is unavailable
"""
from datetime import datetime
from bson.objectid import ObjectId

class MockDatabase:
    """Simple in-memory mock database"""
    
    def __init__(self):
        self.users = {}
        self.assessments = {}
        self.reports = {}
        
    def add_user(self, email, user_doc):
        """Add user to mock DB"""
        user_id = str(ObjectId())
        user_doc["_id"] = user_id
        self.users[email] = user_doc
        return user_id
        
    def find_user_by_email(self, email):
        """Find user by email"""
        return self.users.get(email)
        
    def find_user_by_id(self, user_id):
        """Find user by ID"""
        for user in self.users.values():
            if str(user.get("_id")) == user_id:
                return user
        return None
        
    def update_user(self, user_id, update_data):
        """Update user"""
        for user in self.users.values():
            if str(user.get("_id")) == user_id:
                user.update(update_data)
                return user
        return None

# Global mock DB instance
mock_db = MockDatabase()
