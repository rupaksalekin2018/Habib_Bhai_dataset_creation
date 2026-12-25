# Hourly Electricity Theft Datasets from Belgium, Spain and Uruguay with Synthetic Labels

This folder has three separate datasets. Each dataset has its own README file.
The README file of a dataset has the full methodology. You can use its text in a paper or in a data record.

| Folder | Source | File with all meters | Meters | First day | Last day |
| --- | --- | --- | --- | --- | --- |
| Fluvius_Belgium | Fluvius | data/belgium.csv | 2,166 | 1 January 2024 | 31 December 2024 |
| GoiEner_Spain | GoiEner | data/spain.csv | 14,833 | 4 November 2014 | 7 June 2022 |
| ECD_UY_Uruguay | ECD-UY | data/uruguay.csv | 83,219 | 1 January 2019 | 6 November 2020 |

The file with all meters has no splits. The same readings are also in train.csv, validation.csv and test.csv.
Use the one file or the three split files, but not both.

## Part of the sources that we used

We used all the available years of each source. We used only the homes.

| Source | Meters in the source | Homes | Homes after the selection | Length of each record |
| --- | --- | --- | --- | --- |
| Fluvius | 2,400 | 2,400 | 2,166 | 1 year |
| GoiEner | 25,559 | 20,794 | 14,833 | 1.0 to 6.6 years |
| ECD-UY | 110,993 | 101,316 | 83,219 | 1.0 to 1.9 years |

The selection removed meters with less than one year of readings, many empty hours or low use. It also removed street lights and copies.

## Folders and files

```
Theft_Datasets/
  README.md            this file
  PUBLISH.md           text and steps for the publication
  code/                Python code for the three datasets
  Fluvius_Belgium/     dataset 1
  GoiEner_Spain/       dataset 2
  ECD_UY_Uruguay/      dataset 3
    README.md            methodology
    data/                CSV files
    quality_report/      results of the checks, and checksums
    baseline_results/    results of the two test models
  upload/              one zip file for each dataset, with its code
  work/                clean readings before the theft (temporary)
```

The three dataset folders have the same parts.
GitHub does not have the folders `data`, `upload` and `work`, because they are too large.
The datasets are not published yet. You can make the CSV files with the steps below.

## How to repeat the work

You need Python 3.12 and a computer with 16 GB of memory.

1. Get the code:

```
git clone https://github.com/rupaksalekin2018/Habib_Bhai_dataset_creation.git
cd Habib_Bhai_dataset_creation/code
pip install -r requirements.txt
```

2. Get the source files. The file `code/sources.csv` gives the download page and the MD5 checksum of each file. Put the files in this structure:

```
source_files/
  Fluvius (Belgium)/   extract the two zip files here
  GoiEner (Spain)/     imp-pre.tzst, imp-in.tzst, imp-post.tzst, metadata.csv
  Household/           the 23 files consumption_data_201901.csv.tar.gz to 202011
  Customers/           customers.csv
```

3. Open `code/settings.py`. Set `RAW` to your folder, for example `RAW = Path("/data/source_files")`.
4. Run one command for each dataset:

```
python run.py fluvius
python run.py goiener
python run.py uruguay
```

You can do one dataset only. It is not necessary to get the source files of the other datasets.

| Dataset | Source files | Free disk space | Approximate time |
| --- | --- | --- | --- |
| fluvius | 6.4 GB | 2 GB | 5 minutes |
| goiener | 1.9 GB | 15 GB | 35 minutes |
| uruguay | 24 GB | 50 GB | 70 minutes |

We measured the time on a Mac with 16 GB of memory and an external drive.
The command makes the CSV files again. It then compares them with the published checksums. It must show "identical" for each file.

We did this test on 25 December 2026. We used a new copy from GitHub, a new Python installation and the source files.
All 21 CSV files were identical. The scores of the two test models were also the same. We used the same computer for the two runs.

## Scripts

| Script | Task |
| --- | --- |
| run.py | Does all the steps for one dataset |
| settings.py | Has all the settings in one place |
| check_sources.py | Finds missing or different source files |
| prepare_fluvius.py, prepare_goiener.py, prepare_uruguay.py | Make clean hourly readings from one source |
| common.py | Selects the meters and fills the empty hours |
| theft_models.py | Has the 12 theft equations |
| make_dataset.py | Adds the theft and writes the CSV files |
| check_dataset.py | Does the 13 checks |
| checksums.py | Compares the CSV files with the published files |
| load_data.py | Reads a dataset for the training |
| train_ml.py, train_dl.py | Train the two test models |
| results.py | Calculates the scores |
| make_zip.py | Makes the zip file for the publication |
| test_theft_models.py | Has small tests of the code. Run `pytest` |

## Licences

| Part | Licence |
| --- | --- |
| Fluvius_Belgium and ECD_UY_Uruguay: labels and text | CC BY 4.0 |
| GoiEner_Spain: data, labels and text | CC BY-SA 4.0 |
| Code | MIT |

Section 7 of each dataset README gives the licence of the source.

## Open point

Add the names of the authors and their institution before you publish the datasets. Write the names in `code/LICENSE`, in `GoiEner_Spain/LICENSE.txt` and in the data records.

## Comparison with the SGCC dataset

| Item | SGCC | These datasets |
| --- | --- | --- |
| Resolution | 1 day | 1 hour |
| Label for each meter | Yes | Yes |
| Label for each day and hour | No | Yes |
| Type of theft | Not given | 12 classes |
| Start and end of the theft | Not given | Given |
| True readings during the theft | Not given | Given |
| Empty cells | Many | None. A column gives the number of filled hours |
| Splits for training and test | No | Yes |
| Origin of the labels | Reported by the utility | Synthetic |

The labels of SGCC come from the utility. Our labels are synthetic.
Thus, our datasets have more detail, but they do not replace tests on real theft.

TDD2022 (Zidi et al., https://doi.org/10.1016/j.jksuci.2022.05.007) also has hourly readings and synthetic theft. It has 6 theft types and 16 types of consumer. Our datasets have 12 theft types and up to 83,219 real homes. Compare your work with TDD2022 also.

SGCC reference: Zheng, Yang, Niu, Dai, Zhou. Wide and deep convolutional neural networks for electricity-theft detection to secure smart grids. IEEE Transactions on Industrial Informatics, 2018. https://doi.org/10.1109/TII.2017.2785963
