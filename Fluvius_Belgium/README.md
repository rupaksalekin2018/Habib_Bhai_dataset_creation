# Hourly electricity theft dataset from Belgian homes (Fluvius, synthetic labels)

This dataset has hourly electricity readings from homes in Flanders, Belgium.
We added synthetic theft to 217 of the 2,166 meters.
The source readings are real. The theft is not real.

| Item | Value |
| --- | --- |
| Period | 1 January 2024 to 31 December 2024 |
| Days | 366 |
| Meters | 2,166 |
| Hourly readings | 19,026,144 |
| Meters with theft | 217 (10.0%) |
| Meter-days with theft | 22,017 (2.8%) |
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
| heat_pump, electric_vehicle, solar_panels | 1 if the source reports the equipment |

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
- The times are Belgian local time. On 31 March 2024 the hour 02:00 does not exist. We fill it, and `hours_filled` shows 1. On 27 October 2024 the hour 02:00 occurs two times. We use the mean of the two hours.
- All meters in the source are homes. The source is not a random sample. Each of its eight groups (solar panels, heat pump, electric vehicle and their combinations) has 300 meters. The source contains some homes two times, under two numbers. We keep the first copy only. The readings are energy from the grid. A home with solar panels can have zero readings during the day without theft.
- We keep a meter if 99% or more of its hours are measured.
- We keep a meter if it used 0.2 kWh or more on 90% or more of the days. This rule removes empty homes.
- We fill an empty hour with the same hour and weekday of the nearest week. This occurs only for the clock change in March.
- If two meters have the same readings for the full year, we keep the first one.
- We round all readings to 0.001 kWh.

| Step | Meters |
| --- | --- |
| home meters in the source | 2400 |
| meters with enough measured hours | 2400 |
| meters with regular use | 2199 |
| meters without copies (final) | 2166 |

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
| 1 | 13 | 3 | 3 | 53.5 | 53.5 |
| 2 | 13 | 2 | 3 | 28.91 | 28.91 |
| 3 | 13 | 2 | 3 | 50.2 | 50.2 |
| 4 | 13 | 2 | 3 | 15.89 | 15.89 |
| 5 | 13 | 2 | 3 | 50.22 | 69.75 |
| 6 | 13 | 2 | 3 | 13.81 | 13.81 |
| 7 | 13 | 2 | 3 | 36.51 | 36.51 |
| 8 | 13 | 2 | 3 | 28.36 | 28.36 |
| 9 | 13 | 2 | 3 | 0.0 | 81.29 |
| 10 | 13 | 2 | 3 | 0.0 | 102.59 |
| 11 | 13 | 2 | 3 | 0.0 | 29.59 |
| 12 | 13 | 2 | 3 | 51.1 | 70.82 |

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


| Measure | Gradient boosting | Convolutional network |
| --- | --- | --- |
| training meters | 1520 | 1520 |
| test meters | 328 | 328 |
| ROC AUC | 0.794 | 0.775 |
| average precision | 0.461 | 0.421 |
| F1 | 0.407 | 0.387 |
| precision | 0.611 | 0.462 |
| recall | 0.306 | 0.333 |

These models are simple. They show that the data can train a model. They are not the best possible result.
The scores come from one random choice of theft meters. A different seed can change them by several hundredths. The test split has only 36 theft meters. Thus, the scores of this dataset are not precise.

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

- `Fluvius (Belgium)/`: the two unzipped folders with the P6269 CSV files

Run these commands in the code folder (Python 3.12). The command make_dataset.py replaces the files in the data folder.

```
pip install -r requirements.txt
pytest
python prepare_fluvius.py
python make_dataset.py fluvius
python check_dataset.py fluvius
python train_ml.py fluvius
python train_dl.py fluvius
```

You can change the theft rate and the class shares:

```
python make_dataset.py fluvius --rate 0.05 --mix weighted --out ../my_variant
```

The paths and all settings are in settings.py. The random seed is 2026.

## Related datasets

- SGCC has daily readings of 1,035 days and labels from the utility, but no type or date of theft [5].
- TDD2022 has hourly readings, synthetic theft and six theft types, but only 16 types of consumer [6].
- A 2026 study searched for open hourly data with theft that inspectors confirmed. It found none [4].

## Source and licence

- Fluvius, dataset 1.50, consumption profiles of digital electricity meters, quarter-hour values for a full year, 2024 files. Fluvius updated the data on 10 November 2026. [Data](https://opendata.fluvius.be/explore/dataset/1_50-verbruiksprofielen-dm-elek-kwartierwaarden-voor-een-volledig-jaar/). [Licence](https://opendata.fluvius.be/p/licentieopendatafluvius/).
- The Fluvius open data licence permits changes and redistribution. You must name Fluvius and give the date of the last update. Fluvius did not make, check or approve this dataset.
- Changes to the source: selection of meters, hourly readings, filled gaps, rounding and synthetic theft.
- Our labels and text have the licence CC BY 4.0. The code has the MIT licence.

## References

1. Jokar, Arianpoo, Leung. Electricity theft detection in AMI using customers' consumption patterns. IEEE Transactions on Smart Grid, 2016. [doi.org/10.1109/TSG.2015.2425222](https://doi.org/10.1109/TSG.2015.2425222)
2. Zheng, Chen, Wang, Kang, Xia. A novel combined data-driven approach for electricity theft detection. IEEE Transactions on Industrial Informatics, 2019. [doi.org/10.1109/TII.2018.2873814](https://doi.org/10.1109/TII.2018.2873814)
3. Kawoosa, Prashar, Faheem, Jha, Khan. Using machine learning ensemble method for detection of energy theft in smart meters. IET Generation, Transmission & Distribution, 2023. [doi.org/10.1049/gtd2.12997](https://doi.org/10.1049/gtd2.12997)
4. Duarte, García Sierra, Rosero García. Interpretable evidence fusion for controlled fraud-episode screening in advanced metering infrastructure. Processes, 2026. [doi.org/10.3390/pr14182904](https://doi.org/10.3390/pr14182904)
5. Zheng, Yang, Niu, Dai, Zhou. Wide and deep convolutional neural networks for electricity-theft detection to secure smart grids. IEEE Transactions on Industrial Informatics, 2018. [doi.org/10.1109/TII.2017.2785963](https://doi.org/10.1109/TII.2017.2785963)
6. Zidi, Mihoub, Mian Qaisar, Krichen, Abu Al-Haija. Theft detection dataset for benchmarking and machine learning based classification in a smart grid environment. Journal of King Saud University - Computer and Information Sciences, 2023. [doi.org/10.1016/j.jksuci.2022.05.007](https://doi.org/10.1016/j.jksuci.2022.05.007)
