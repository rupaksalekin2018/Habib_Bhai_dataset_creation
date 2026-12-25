# How to publish the datasets

Name of the full work: **Hourly Electricity Theft Datasets from Belgium, Spain and Uruguay with Synthetic Labels**

Make one record for each dataset:

| Dataset | Data repository | Licence | Zip file | Size |
| --- | --- | --- | --- | --- |
| Fluvius (Belgium) | Mendeley Data | CC BY 4.0 | SynElecTh_Fluvius_Belgium.zip | 0.12 GB |
| ECD-UY (Uruguay) | Mendeley Data | CC BY 4.0 | SynElecTh_ECD_UY_Uruguay.zip | 6.3 GB |
| GoiEner (Spain) | Zenodo | CC BY-SA 4.0 | SynElecTh_GoiEner_Spain.zip | 2.4 GB |

In July 2026, a help page of Elsevier gave three licences for Mendeley Data: CC0, CC BY and CC BY-NC. CC BY-SA was not in the list. Thus, publish the Spanish dataset on Zenodo. If Mendeley Data shows CC BY-SA 4.0 in its licence list, you can use Mendeley Data also for Spain.

The limit of Mendeley Data is 10 GB for each dataset. All the zip files are smaller than this limit.

Each zip file has the main README file, the metadata, the code and one source with its 16 variants. You can use one zip file without the other two.

1. Write the names of the authors in `code/LICENSE` and in `sources/GoiEner_Spain/LICENSE.txt`. Then make the zip files again: `python make_zip.py fluvius`, `python make_zip.py goiener` and `python make_zip.py uruguay`.
2. Go to https://data.mendeley.com, or to https://zenodo.org for Spain. Sign in and make a new dataset.
3. Upload the zip file from the folder `upload`. Upload the README.md file of the dataset as a separate file also.
4. Copy the title, description, steps and keywords from this file.
5. Add the authors, the institution and the related links.
6. Select the licence from the table above.
7. Save the draft. Ask your supervisor to read it. Then select "Publish".

You cannot easily remove a published version. Read the draft carefully.

## Text for all three records

**Steps to reproduce**
Install the packages in requirements.txt. Get the source files in the list original/source_files.csv. Set the source folder in settings.py. Run the command run.py with the name of the dataset. The script compares the new files with the published checksums. The random seed is 2026. The README file has the full methodology.

**Keywords**
electricity theft; non-technical losses; smart meter; hourly load profile; synthetic labels; anomaly detection; machine learning; deep learning

## Record 1: Fluvius

**Title:** Hourly electricity theft dataset from Belgian homes (Fluvius, synthetic labels)

**Description:** This dataset has one year (2024) of hourly electricity readings from 2,166 homes in Flanders, Belgium. The readings come from 15-minute open data of Fluvius. The dataset has 16 variants. A variant has synthetic theft in 1%, 2%, 5%, 10%, 15%, 20%, 25% or 30% of the meters. The 12 theft classes have equal or unequal shares. Each theft has a length of 7, 15 or 30 days. Each theft has a class, a start date, an end date and its parameters. Each meter, day and hour has a label. The dataset also has the true readings of the theft days. The file load_profiles.csv has the true readings of all the meters. Each variant has only the days that the theft changed. A script makes the full files. The variant with 10% and equal shares also has its full files: belgium.csv, and separate training, validation and test files. A meter is in one split only. The theft is synthetic. The dataset does not show real theft. Source: Fluvius open data, dataset 1.50, updated on 10 November 2026, under the Fluvius open data licence. Fluvius did not make or approve this dataset.

**Related links:** https://opendata.fluvius.be/explore/dataset/1_50-verbruiksprofielen-dm-elek-kwartierwaarden-voor-een-volledig-jaar/

## Record 2: GoiEner

**Title:** Hourly electricity theft dataset from Spanish homes (GoiEner, synthetic labels)

**Description:** This dataset has hourly electricity readings from 14,833 homes in Spain. The readings are from 4 November 2014 to 7 June 2022. Each home has 1.0 to 6.6 years of readings. The readings come from the GoiEner smart meter data. The dataset has 16 variants. A variant has synthetic theft in 1%, 2%, 5%, 10%, 15%, 20%, 25% or 30% of the meters. The 12 theft classes have equal or unequal shares. A theft meter has one theft period in each year. Each theft has a length of 7, 15 or 30 days. Each theft has a class, a start date, an end date and its parameters. Each meter, day and hour has a label. The dataset also has the true readings of the theft days. The file load_profiles.csv has the true readings of all the meters. Each variant has only the days that the theft changed. A script makes the full files. The variant with 10% and equal shares also has its full files: spain.csv, and separate training, validation and test files. A meter is in one split only. The theft is synthetic. The dataset does not show real theft.

**Source and licence:** GoiEner smart meters data (Quesada Granja, Borges Hernández, Astigarraga, Merveille, 2022). We changed the source data. This dataset has the licence CC BY-SA 4.0.

**Related links:** https://doi.org/10.5281/zenodo.7362094 and https://doi.org/10.1038/s41597-023-02846-0

## Record 3: ECD-UY

**Title:** Hourly electricity theft dataset from homes in Uruguay (ECD-UY, synthetic labels)

**Description:** This dataset has hourly electricity readings from 83,219 homes in Uruguay. The readings are from 1 January 2019 to 6 November 2020. Each home has 1.0 to 1.9 years of readings. The readings come from the 15-minute ECD-UY data (CC0). The dataset has 16 variants. A variant has synthetic theft in 1%, 2%, 5%, 10%, 15%, 20%, 25% or 30% of the meters. The 12 theft classes have equal or unequal shares. A theft meter has one theft period in each year. Each theft has a length of 7, 15 or 30 days. Each theft has a class, a start date, an end date and its parameters. Each meter, day and hour has a label. The dataset also has the true readings of the theft days. The file load_profiles.csv has the true readings of all the meters. Each variant has only the days that the theft changed. A script makes the full files. The variant with 10% and equal shares also has its full files: uruguay.csv, and separate training, validation and test files. A meter is in one split only. The theft is synthetic. The dataset does not show real theft.

**Related links:** https://doi.org/10.6084/m9.figshare.c.5428608.v1 and https://doi.org/10.1038/s41597-022-01122-x
