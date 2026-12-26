from app.database import db

print("Connected!")

print("Database Name:")
print(db.name)

print()

print("Collections:")
print(db.list_collection_names())