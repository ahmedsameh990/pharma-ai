
import pandas as pd
df = pd.read_csv("data/processed/drugs_unified.csv")
print(df[df["active"].str.contains("AMOXICILLIN", case=False, na=False)]["active"].unique())
print(df[df["active"].str.contains("CEPHALEXIN|CEFALEXIN", case=False, na=False)]["active"].unique())