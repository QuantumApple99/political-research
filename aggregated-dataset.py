import os
import re
import pandas as pd

def parse_year_range(filename):
    digits = re.search(r'\d+', filename).group()
    if len(digits) == 8:
        year1, year2 = int(digits[:4]), int(digits[4:])
    else:
        chunk1, chunk2 = int(digits[:2]), int(digits[2:])
        year1 = 1900 + chunk1
        year2 = 2000 + chunk2 if chunk2 == 0 else 1900 + chunk2
    return f'{year1}-{year2}'

bios = []
for file in os.walk('./csv-bios'):
    bios = file[2]

columns = ['name', 'party', 'bio', 'year']
aggregated_data = pd.DataFrame(columns=columns)

for item in bios:
    year_range = parse_year_range(item)
    temp_df = pd.read_csv(f'./csv-bios/{item}')
    for i in range(0, len(temp_df)):
        if temp_df.loc[i, 'party'] == 'Democrat':
            aggregated_data.loc[len(aggregated_data)] = [temp_df.loc[i, 'name'], temp_df.loc[i, 'party'], temp_df.loc[i, 'bio'], year_range]

print(aggregated_data)
aggregated_data.to_csv('dataset-builder/primary-dataset.csv', index=False)