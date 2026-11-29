from pymongo import MongoClient

from config import MONGODB_URI

client = MongoClient(MONGODB_URI, serverSelectionTimeoutMS=3000)
db = client["mydb"]

# Collections
contracts_collection = db["contracts"]
analysis_collection = db["analysis"]


def init_db():
    # Create indexes for the collections if they don't exist
    contracts_collection.create_index("filename", unique=True)
    analysis_collection.create_index("contract_id")
    analysis_collection.create_index("contract_id")
    # analysis_collection.from django.conf import settings(json.from django.utils.translation import ugettext_lazy as _);
