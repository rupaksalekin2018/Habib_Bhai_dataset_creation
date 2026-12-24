# Hourly electricity theft datasets

This folder has three separate datasets. Each dataset has its own README file.

| Folder | Source | Meters | Period |
| --- | --- | --- | --- |
| Fluvius_Belgium | Fluvius | 2,166 | January to December 2024 |
| GoiEner_Spain | GoiEner | 13,371 | June 2021 to May 2022 |
| ECD_UY_Uruguay | ECD-UY | 82,102 | October 2019 to September 2020 |

The folder `code` has the Python code for all three datasets.
The folder `upload` has one zip file for each dataset. It is not on GitHub.
The file `PUBLISH.md` has the text and the steps for Mendeley Data.

The GitHub repository has the code, the README files and the reports. It does not have the CSV files, because they are too large for GitHub.
The datasets are not published yet.

## Open points

These points must be closed before publication:

- Names of the authors and their institution.
- Title of the paper that defines the 12 theft classes.
- Length of the theft. It is 30 to 180 days now. We have no published source for this range.

## Comparison with the SGCC dataset

| Item | SGCC | These datasets |
| --- | --- | --- |
| Resolution | 1 day | 1 hour |
| Label for each meter | Yes | Yes |
| Label for each day and hour | No | Yes |
| Type of theft | Not given | 12 classes |
| Start and end of the theft | Not given | Given |
| True readings during the theft | Not given | Given |
| Empty cells | Many | None. The filled hours are counted |
| Splits for training and test | No | Yes |
| Origin of the labels | Reported by the utility | Synthetic |

The labels of SGCC come from the utility. Our labels are synthetic.
Thus, our datasets have more detail, but they do not replace tests on real theft.

TDD2022 (Zidi et al., https://doi.org/10.1016/j.jksuci.2022.05.007) also has hourly readings and synthetic theft. It has 6 theft types and 16 types of consumer. Our datasets have 12 theft types and up to 82,102 real homes. Compare your work with TDD2022 also.

SGCC reference: Zheng, Yang, Niu, Dai, Zhou. Wide and deep convolutional neural networks for electricity-theft detection to secure smart grids. IEEE Transactions on Industrial Informatics, 2018. https://doi.org/10.1109/TII.2017.2785963
