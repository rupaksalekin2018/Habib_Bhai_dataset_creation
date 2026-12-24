# Hourly electricity theft datasets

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

The folder `code` has the Python code for all three datasets.
The folder `upload` has one zip file for each dataset. It is not on GitHub.
The file `PUBLISH.md` has the text and the steps for Mendeley Data.

The GitHub repository has the code, the README files and the reports. It does not have the CSV files, because they are too large for GitHub.
The datasets are not published yet.

## Open points

Close these points before you publish the datasets:

- Names of the authors and their institution.
- Title of the paper that defines the 12 theft classes.
- Length of the theft. It is 30 to 180 days in each year now. We have no published source for this range.
- Licence of the GoiEner source. Its Zenodo record shows CC BY 4.0 in one place and CC BY-SA in a different place.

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
