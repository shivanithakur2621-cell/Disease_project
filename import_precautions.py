import pandas as pd
import mysql.connector

# connect to database
db = mysql.connector.connect(
    host="localhost",
    user="root",
    password="Admin@123",
    database="flask_auth"
)

# use buffered cursor (important fix)
cursor = db.cursor(buffered=True)

# read csv
df = pd.read_csv("symptom_precaution.csv")

for index, row in df.iterrows():

    disease = row["Disease"]

    # find disease id
    cursor.execute(
        "SELECT id FROM diseases WHERE disease_name=%s",
        (disease,)
    )

    result = cursor.fetchone()

    if result:

        disease_id = result[0]

        # loop precautions columns
        for col in df.columns[1:]:

            precaution = row[col]

            if pd.notna(precaution):

                cursor.execute(
                    "INSERT INTO precautions (disease_id, precaution) VALUES (%s,%s)",
                    (disease_id, precaution)
                )

db.commit()

cursor.close()
db.close()

print("Precautions Imported Successfully!")