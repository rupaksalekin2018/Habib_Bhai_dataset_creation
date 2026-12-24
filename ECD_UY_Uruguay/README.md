# Hourly electricity theft dataset from homes in Uruguay (ECD-UY, synthetic labels)

This dataset has hourly electricity readings from homes in Uruguay.
We added synthetic theft to 8,210 of the 82,102 meters.
The source readings are real. The theft is not real.

| Item | Value |
| --- | --- |
| Period | 1 October 2019 to 30 September 2020 |
| Days | 366 |
| Meters | 82,102 |
| Hourly readings | 721,183,968 |
| Meters with theft | 8,210 (10.0%) |
| Meter-days with theft | 850,848 (2.8%) |
| Unit | kWh for each hour |

## Files

| File | Content |
| --- | --- |
| data/train.csv | 70% of the meters |
| data/validation.csv | 15% of the meters |
| data/test.csv | 15% of the meters |
| data/meters.csv | One row for each meter: split, label and source information |
| data/theft_events.csv | Class, dates and parameters of each theft |
| data/true_readings_of_theft_days.csv | Readings before we added the theft |
| quality_report/ | Results of the quality checks |
| baseline_results/ | Test results of two models |
| code/ | All the Python code |

A meter is in one split only. Each split has all 12 theft classes.

## Columns of the train, validation and test files

Each row is one day of one meter. The rows are in order of meter and date.

| Column | Meaning |
| --- | --- |
| meter_id | Number of the meter |
| date | Local date |
| h00 to h23 | Reported energy in kWh. h00 is the hour from 00:00 to 01:00 |
| hours_filled | Number of hours that had no measured value (0 to 24) |
| theft | 1 if theft changed one or more readings on this day |
| theft_class | 0 for normal, 1 to 12 for the theft class |
| y00 to y23 | Hourly label. 1 if theft changed the reading of this hour |

There are no empty cells. Use h00 to h23 as the model input.
Do not use meter_id, hours_filled, the labels or the theft files as model input.

Other columns in meters.csv:

| Column | Meaning |
| --- | --- |
| tariff | UTE tariff code |
| contract_power_kw | contract power |

## How to load the data

```python
import pandas as pd

train = pd.read_csv("data/train.csv")
hours = [f"h{hour:02d}" for hour in range(24)]

# Machine learning: one row for each day
x = train[hours]
y = train["theft"]

# Deep learning: one array (meters, days, 24)
x = train[hours].to_numpy("float32").reshape(-1, 366, 24)
y = train["theft"].to_numpy().reshape(-1, 366).max(axis=1)
```

## How we made the hourly readings

- Source resolution: 15 minutes. We add the four readings of each hour.
- An hour is measured only if all its source readings are present and valid.
- The source uses Unix time. We change it to local time (UTC-3). Uruguay had no clock change in this period. The period includes the first months of the COVID-19 pandemic.
- We keep the residential tariffs TRS, TRD, TRT, TCB, TCBD and TCBT. Some street lights also have these tariffs. We remove them with the rule below.
- We keep a meter if 99% or more of its hours are measured.
- We keep a meter if it used 0.2 kWh or more on 90% or more of the days. This rule removes empty homes.
- We fill an empty hour with the same hour and weekday of the nearest week. About 80% of the filled hours are on 6 days with a general loss of data, such as 3 July 2020. On that day almost all meters have filled hours. Use hours_filled to remove such days from a daily test.
- A meter is a street light if it uses no energy from 11:00 to 15:00 on more than 90% of the days. We remove it.
- If two meters have the same readings for the full year, we keep the first one.
- We round all readings to 0.001 kWh.

| Step | Meters |
| --- | --- |
| home meters in the source | 101316 |
| meters with enough measured hours | 95453 |
| meters with regular use | 82185 |
| meters that are not street lights | 82102 |
| meters without copies (final) | 82102 |

## How we added the theft

1. We select 10% of the meters at random. The 12 classes have equal shares.
2. Each selected meter has one theft period of 30 to 180 days.
3. The theft period starts on a random day after the first 30 days.
4. The reduction factor a is a random number from 0.2 to 0.8.
5. All other days keep the true readings.

In the table, x is the true reading and y is the reported reading.
The peak window has the 4 hours in sequence with the highest mean use of the meter in the theft period.

| Class | Name | Rule for each day | Reference |
| --- | --- | --- | --- |
| 1 | Constant reduction | y = a x | [1], [2] |
| 2 | Zero reading in the peak window | y = 0 in the window | [2] |
| 3 | Random reduction each hour | y = a(t) x, new a for each hour | [2], [3] |
| 4 | Reduction in the peak window | y = a x in the window | Based on [3] |
| 5 | Random share of the daily mean | y = a(t) mean(x) | [2], [3] |
| 6 | Upper limit | y = min(x, a max(x)) | Based on [2] |
| 7 | Constant subtraction | y = max(x - a mean(x), 0) | Based on [2] |
| 8 | Growing reduction in the day | The factor goes from 1 at 00:00 to a at 23:00 | Design of this dataset |
| 9 | Daily mean | y = mean(x) | [3] |
| 10 | Reversed day | y(t) = x(23 - t) | [3] |
| 11 | Peak energy moved to other hours | y = a x in the window. The other 20 hours get the rest | Design of this dataset |
| 12 | Replay of a low day | y = lowest day of the 30 days before the theft. The true day stays if it is lower | Design of this dataset |

Classes 9, 10 and 11 do not change the daily energy. They lower the bill only if the price changes during the day.

| Class | Train | Validation | Test | Energy loss, median % | Profile change, median % |
| --- | --- | --- | --- | --- | --- |
| 1 | 479 | 103 | 103 | 51.3 | 51.3 |
| 2 | 479 | 103 | 103 | 25.85 | 25.85 |
| 3 | 479 | 102 | 103 | 49.99 | 49.99 |
| 4 | 479 | 102 | 103 | 12.55 | 12.55 |
| 5 | 479 | 102 | 103 | 49.98 | 62.15 |
| 6 | 479 | 102 | 103 | 18.8 | 18.8 |
| 7 | 479 | 102 | 103 | 44.01 | 44.01 |
| 8 | 479 | 102 | 103 | 28.39 | 28.39 |
| 9 | 479 | 102 | 103 | 0.0 | 58.32 |
| 10 | 479 | 102 | 103 | 0.0 | 81.51 |
| 11 | 479 | 102 | 103 | 0.0 | 28.26 |
| 12 | 479 | 102 | 103 | 41.2 | 61.14 |

Energy loss is the part of the energy that the meter did not report.
Profile change is the sum of all hourly changes divided by the true energy.

## Quality checks

`check_dataset.py` reads the CSV files again and compares them with the source readings.
All checks have zero failures. The checks include:

- Each theft agrees with the equation of its class.
- No reading changed outside a theft period.
- The hourly, daily and class labels are correct.
- No row is missing or repeated, and no cell is empty.
- No meter is in two splits, and no two meters have the same true readings.

The file quality_report/filled_hours.csv compares the theft rate of meters with few and many filled hours.

## Baseline results

The task is to find the meters with theft from one year of readings.
We set the threshold on the validation split. The table shows the test split.
To save time, we used a random sample of 10,000 meters from each split.

| Measure | Gradient boosting | Convolutional network |
| --- | --- | --- |
| training meters | 10000 | 10000 |
| test meters | 10000 | 10000 |
| ROC AUC | 0.81 | 0.858 |
| average precision | 0.599 | 0.637 |
| F1 | 0.568 | 0.579 |
| precision | 0.746 | 0.664 |
| recall | 0.459 | 0.513 |

These models are simple. They show that the data can train a model. They are not the best possible result.
The scores come from one random choice of theft meters. A different seed can change them by several hundredths.

## Limits

- The labels are synthetic. A good result here does not prove that a model finds real theft.
- We do not know if some source meters had real theft. Their label is 0.
- The theft rate of 10%, the equal class shares and the length of the theft are our choices. They do not measure real theft.
- We found no published source that gives 30 to 180 days as the usual length of theft. A recent study [4] used 7, 15 and 30 days.
- Classes 8, 11 and 12 do not come from a published equation. Report the results of each class separately.
- The theft is simulated on the hourly values. It does not simulate the electrical fault or the meter software.
- The rules for selection of meters remove homes with very low use.

## How to run the code

To train the models, you do not need the source files.
To make the dataset again, download the source files. Then set RAW in settings.py to their folder.
The code uses these files in RAW:

- `Household/`: the monthly files from 201910 to 202009. `Customers/customers.csv`

Run these commands in the code folder (Python 3.12). The command make_dataset.py replaces the files in the data folder.

```
pip install -r requirements.txt
pytest
python prepare_uruguay.py
python make_dataset.py uruguay
python check_dataset.py uruguay
python train_ml.py uruguay --meters 10000
python train_dl.py uruguay --meters 10000 --epochs 15
```

You can change the theft rate and the class shares:

```
python make_dataset.py uruguay --rate 0.05 --mix weighted --out ../my_variant
```

The paths and all settings are in settings.py. The random seed is 2026.

## Related datasets

- SGCC has daily readings of 1,035 days and labels from the utility, but no type or date of theft [5].
- TDD2022 has hourly readings, synthetic theft and six theft types, but only 16 types of consumer [6].
- A 2026 study searched for open hourly data with theft that inspectors confirmed. It found none [4].

## Source and licence

- ECD-UY, 2021. [doi.org/10.6084/m9.figshare.c.5428608.v1](https://doi.org/10.6084/m9.figshare.c.5428608.v1). Paper: Chavat et al., Scientific Data, 2022, [doi.org/10.1038/s41597-022-01122-x](https://doi.org/10.1038/s41597-022-01122-x).
- The source has the licence CC0. It permits changes and redistribution. We cite the source as good practice.
- Changes to the source: selection of meters, hourly readings, filled gaps, rounding and synthetic theft.
- Our labels and text have the licence CC BY 4.0. The code has the MIT licence.

## References

1. Jokar, Arianpoo, Leung. Electricity theft detection in AMI using customers' consumption patterns. IEEE Transactions on Smart Grid, 2016. [doi.org/10.1109/TSG.2015.2425222](https://doi.org/10.1109/TSG.2015.2425222)
2. Zheng, Chen, Wang, Kang, Xia. A novel combined data-driven approach for electricity theft detection. IEEE Transactions on Industrial Informatics, 2019. [doi.org/10.1109/TII.2018.2873814](https://doi.org/10.1109/TII.2018.2873814)
3. Kawoosa, Prashar, Faheem, Jha, Khan. Using machine learning ensemble method for detection of energy theft in smart meters. IET Generation, Transmission & Distribution, 2023. [doi.org/10.1049/gtd2.12997](https://doi.org/10.1049/gtd2.12997)
4. Duarte, García Sierra, Rosero García. Interpretable evidence fusion for controlled fraud-episode screening in advanced metering infrastructure. Processes, 2026. [doi.org/10.3390/pr14182904](https://doi.org/10.3390/pr14182904)
5. Zheng, Yang, Niu, Dai, Zhou. Wide and deep convolutional neural networks for electricity-theft detection to secure smart grids. IEEE Transactions on Industrial Informatics, 2018. [doi.org/10.1109/TII.2017.2785963](https://doi.org/10.1109/TII.2017.2785963)
6. Zidi, Mihoub, Mian Qaisar, Krichen, Abu Al-Haija. Theft detection dataset for benchmarking and machine learning based classification in a smart grid environment. Journal of King Saud University - Computer and Information Sciences, 2023. [doi.org/10.1016/j.jksuci.2022.05.007](https://doi.org/10.1016/j.jksuci.2022.05.007)
