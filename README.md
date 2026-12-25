# Hourly Electricity Theft Datasets from Belgium, Spain and Uruguay with Synthetic Labels

This work has three separate datasets, one for each country. The short name of the work is SynElecTh.
Each dataset has 16 variants. A variant has theft in 1%, 2%, 5%, 10%, 15%, 20%, 25% or 30% of the meters. The 12 theft classes have equal shares (uniform) or unequal shares (nonuniform).
Each dataset has its own README file with the full methodology. You can use its text in a paper or in a data record.

| Folder | Source | File with all meters | Meters | First day | Last day |
| --- | --- | --- | --- | --- | --- |
| [Fluvius_Belgium](sources/Fluvius_Belgium/README.md) | Fluvius | belgium.csv | 2,166 | 1 January 2024 | 31 December 2024 |
| [GoiEner_Spain](sources/GoiEner_Spain/README.md) | GoiEner | spain.csv | 14,833 | 4 November 2014 | 7 June 2022 |
| [ECD_UY_Uruguay](sources/ECD_UY_Uruguay/README.md) | ECD-UY | uruguay.csv | 83,219 | 1 January 2019 | 6 November 2020 |

The file with all meters has no splits. The same readings are also in train.csv, validation.csv and test.csv.
Use the one file or the three split files, but not both. These full files are ready for the reference variant: 10% theft meters and equal shares.
For the other variants, one command makes the full files.

## Variants

| Theft meters (%) | 1 | 2 | 5 | 10 | 15 | 20 | 25 | 30 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Belgium | 22 | 43 | 108 | 217 | 325 | 433 | 542 | 650 |
| Spain | 148 | 297 | 742 | 1,483 | 2,225 | 2,967 | 3,708 | 4,450 |
| Uruguay | 832 | 1,664 | 4,161 | 8,322 | 12,483 | 16,644 | 20,805 | 24,966 |

- A meter with theft at 1% also has theft at all the higher percentages.
- The split of a meter is the same in all the variants.
- At the same percentage, the two class mixes have the same theft meters.
- The unequal shares are our assumption. The file `metadata/fraud_class_weights.csv` gives them.
- At 1% and 2%, the Belgian dataset has very few theft meters. Some splits do not have all the classes.

The file `metadata/benchmark_summary.csv` gives the numbers for all 48 variants.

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
SynElecTh/
  README.md                       this file
  PUBLISH.md                      text and steps for the publication (only on GitHub)
  metadata/
    source_catalog.csv            the three sources and their licences
    class_definitions.csv         the 12 theft classes and their equations
    fraud_class_weights.csv       shares of the classes in the two mixes
    benchmark_summary.csv         numbers of all the variants
  sources/
    Fluvius_Belgium/
      README.md                   methodology
      original/source_files.csv   download page and checksum of each original file
      standardized/load_profiles.csv   true readings of all the meters
      metadata/
        source_config.yaml        settings
        customer_splits.csv       split of each meter
        variant_summary.csv       numbers of each variant
        variant_classes.csv       numbers of each class in each variant
      variants/
        fraud_01pct/
          uniform/                meters.csv, theft_events.csv, theft_days.csv,
                                  true_readings_of_theft_days.csv
          nonuniform/             the same four files
        fraud_02pct/ to fraud_30pct/   the same two folders
      quality_report/             results of the checks, checksums
      baseline_results/           results of the two test models
    GoiEner_Spain/                the same structure
    ECD_UY_Uruguay/               the same structure
  code/                           Python code
```

The original files are very large and have their own licences. Thus, we give their download pages and not the files.
GitHub does not have the folders `standardized` and `variants`, because they are too large.
Two more folders are only on our computer: `upload` has the zip files, and `work` has temporary arrays.
The datasets are not published yet. You can make the CSV files with the steps below.

## How to repeat the work

You need Python 3.12 and a computer with 16 GB of memory.

1. Get the code:

```
git clone https://github.com/rupaksalekin2018/Habib_Bhai_dataset_creation.git
cd Habib_Bhai_dataset_creation/code
pip install -r requirements.txt
```

2. Get the source files. For each dataset, the file `original/source_files.csv` gives the download page and the MD5 checksum of each file. Put the files in this structure:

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

| Dataset | Source files | New files | Time |
| --- | --- | --- | --- |
| fluvius | 6.4 GB | 0.6 GB | 4 minutes |
| goiener | 1.9 GB | 12 GB | 28 minutes |
| uruguay | 24 GB | 30 GB | 54 minutes |

"New files" is the total size of the dataset and the temporary arrays at the end of the run. Keep more free disk space than this size.
We measured the time and the size on 25 December 2026. We used a Mac with 16 GB of memory and an external drive.
The command makes the CSV files again. It then compares them with the published checksums. It must show "identical" for each file.

We did this test on 25 December 2026. We used a new copy of the code from GitHub, a new Python environment and the source files. All 207 CSV files were identical: 69 files for each dataset. The baseline results were also identical. We did the test on the same computer that made the published files.

## Scripts

| Script | Task |
| --- | --- |
| run.py | Does all the steps for one dataset |
| settings.py | Has all the settings in one place |
| check_sources.py | Finds missing or different source files |
| prepare_fluvius.py, prepare_goiener.py, prepare_uruguay.py | Make clean hourly readings from one source |
| common.py | Selects the meters and fills the empty hours |
| theft_models.py | Has the 12 theft equations |
| variants.py | Selects the theft meters and their classes for each percentage |
| make_dataset.py | Adds the theft and writes the 16 variants |
| make_full_files.py | Writes the full files of one variant |
| check_dataset.py | Does the 17 checks for each variant |
| make_metadata.py | Writes the tables in the metadata folders |
| checksums.py | Compares the CSV files with the published files |
| load_data.py | Reads a variant for the training |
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

Add the names of the authors and their institution before you publish the datasets. Write the names in `code/LICENSE`, in `sources/GoiEner_Spain/LICENSE.txt` and in the data records.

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
| Percentage of theft meters | One | Eight, from 1% to 30% |
| Origin of the labels | Reported by the utility | Synthetic |

The labels of SGCC come from the utility. Our labels are synthetic.
Thus, our datasets have more detail, but they do not replace tests on real theft.

TDD2022 (Zidi et al., https://doi.org/10.1016/j.jksuci.2022.05.007) also has hourly readings and synthetic theft. It has 6 theft types and 16 types of consumer. Our datasets have 12 theft types and up to 83,219 real homes. Compare your work with TDD2022 also.

SGCC reference: Zheng, Yang, Niu, Dai, Zhou. Wide and deep convolutional neural networks for electricity-theft detection to secure smart grids. IEEE Transactions on Industrial Informatics, 2018. https://doi.org/10.1109/TII.2017.2785963
