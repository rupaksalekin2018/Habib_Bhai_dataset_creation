# How to publish the datasets on Mendeley Data

Make one Mendeley record for each dataset. The limit is 10 GB for each dataset.

1. Write the names of the authors in `code/LICENSE`. Then make the zip files again: `python make_zip.py fluvius`, `python make_zip.py goiener` and `python make_zip.py uruguay`.
2. Go to https://data.mendeley.com and sign in. Select "New dataset".
3. Upload the zip file from the folder `upload`. Upload README.md as a separate file also.
4. Copy the title, description, steps and keywords from this file.
5. Add the authors, the institution and the related links.
6. Select the licence CC BY 4.0. For GoiEner, ask the source first if its licence is CC BY 4.0 or CC BY-SA. Then select the same licence.
7. Save the draft. Ask your supervisor to read it. Then select "Publish".

You cannot easily remove a published version. Read the draft carefully.

## Text for all three records

**Steps to reproduce**
Install the packages in requirements.txt. Get the source files in the list sources.csv. Set the source folder in settings.py. Run the command run.py with the name of the dataset. The script compares the new files with the published checksums. The random seed is 2026. The README file has the full methodology.

**Keywords**
electricity theft; non-technical losses; smart meter; hourly load profile; synthetic labels; anomaly detection; machine learning; deep learning

## Record 1: Fluvius

**Title:** Hourly electricity theft dataset from Belgian homes (Fluvius, synthetic labels)

**Description:** This dataset has one year (2024) of hourly electricity readings from 2,166 homes in Flanders, Belgium. The readings come from 15-minute open data of Fluvius. We added synthetic theft to 217 meters. Each theft has a length of 7, 15 or 30 days. There are 12 theft classes. Each theft has a class, a start date, an end date and its parameters. Each meter, day and hour has a label. The dataset also has the true readings of the theft days. The file belgium.csv has all meters. The same readings are also in separate training, validation and test files. A meter is in one split only. The theft is synthetic. The dataset does not show real theft. Source: Fluvius open data, dataset 1.50, updated on 10 November 2026, under the Fluvius open data licence. Fluvius did not make or approve this dataset.

**Related links:** https://opendata.fluvius.be/explore/dataset/1_50-verbruiksprofielen-dm-elek-kwartierwaarden-voor-een-volledig-jaar/

## Record 2: GoiEner

**Title:** Hourly electricity theft dataset from Spanish homes (GoiEner, synthetic labels)

**Description:** This dataset has hourly electricity readings from 14,833 homes in Spain. The readings are from 4 November 2014 to 7 June 2022. Each home has 1.0 to 6.6 years of readings. The readings come from the GoiEner smart meter data. We added synthetic theft to 1,483 meters, with one theft period in each year. Each theft has a length of 7, 15 or 30 days. There are 12 theft classes. Each theft has a class, a start date, an end date and its parameters. Each meter, day and hour has a label. The dataset also has the true readings of the theft days. The file spain.csv has all meters. The same readings are also in separate training, validation and test files. A meter is in one split only. The theft is synthetic. The dataset does not show real theft.

**Related links:** https://doi.org/10.5281/zenodo.7362094 and https://doi.org/10.1038/s41597-023-02846-0

## Record 3: ECD-UY

**Title:** Hourly electricity theft dataset from homes in Uruguay (ECD-UY, synthetic labels)

**Description:** This dataset has hourly electricity readings from 83,219 homes in Uruguay. The readings are from 1 January 2019 to 6 November 2020. Each home has 1.0 to 1.9 years of readings. The readings come from the 15-minute ECD-UY data (CC0). We added synthetic theft to 8,322 meters, with one theft period in each year. Each theft has a length of 7, 15 or 30 days. There are 12 theft classes. Each theft has a class, a start date, an end date and its parameters. Each meter, day and hour has a label. The dataset also has the true readings of the theft days. The file uruguay.csv has all meters. The same readings are also in separate training, validation and test files. A meter is in one split only. The theft is synthetic. The dataset does not show real theft.

**Related links:** https://doi.org/10.6084/m9.figshare.c.5428608.v1 and https://doi.org/10.1038/s41597-022-01122-x
