# Hourly electricity theft dataset from Belgian homes (Fluvius, synthetic labels)

## Summary

This dataset has the hourly electricity readings of 2,166 homes in Flanders, Belgium. Each home has one full year of readings, from 1 January 2024 to 31 December 2024.
We added synthetic theft to 217 meters (10%). There are 12 classes of theft.
Each meter, each day and each hour has a label. The dataset also has the true readings before the theft.
You can use the dataset to train and compare models that find electricity theft.

The readings come from real homes. The theft is synthetic. We did not find or record real theft.

| Item | Value |
| --- | --- |
| First day | 1 January 2024 |
| Last day | 31 December 2024 |
| Meters | 2,166 |
| Meter-days | 792,756 |
| Full years of all meters together | 2,166 |
| Hourly readings | 19,026,144 |
| Meters with theft | 217 |
| Theft periods | 217 |
| Meter-days with theft | 22,017 (2.8%) |
| Unit | kWh for each hour |

## 1. Methodology

### 1.1 Source data

The source is the open dataset 1.50 of Fluvius [7]. Fluvius operates the distribution network in Flanders, Belgium.
The source has the readings of 2,400 digital electricity meters. All the meters are in homes.
It has one reading for each 15 minutes of the year 2024. The unit is kWh.
The source has eight groups with 300 meters each. The groups show if a home has solar panels, a heat pump or an electric vehicle.
Thus, the source is not a random sample of homes in Flanders.
We used the energy that each home took from the grid. We did not use the energy that a home sent to the grid.

### 1.2 Part of the source that we used

We used the full source: all 2,400 meters and the full year 2024. In December 2026, the Fluvius website had this dataset for the year 2024 only.

### 1.3 Hourly readings

We added the four 15-minute readings of each hour.
An hour is measured only if it has all four readings and no reading is negative.
The source gives the start of each reading. The times are local times in Belgium. Two clock changes occur in the year:

- On 31 March 2024, the hour 02:00 does not exist. We filled this hour. The column `hours_filled` shows 1 on this day.
- On 27 October 2024, the hour 02:00 occurs two times. We used the mean of the two hours.

### 1.4 Selection of meters

We used these rules in this sequence:

- **Length:** a long gap has seven or more days in sequence without a complete day. The record of a meter is its longest part without a long gap. We kept a meter if its record has 365 days or more.
- **Measured hours:** we kept a meter if 99% or more of the hours in its record were measured.
- **Regular use:** we kept a meter if it used 0.2 kWh or more on 90% or more of the days. This rule removes empty homes.
- **Street lights:** the other two datasets have a rule for street lights. We did not use it here, because a home with solar panels can take no energy from the grid at noon.
- **Copies:** if two meters had the same readings for the full record, we kept only the first meter. We found 33 such pairs. If we kept the two meters, the same home could be in the training file and in the test file.

| Step | Meters | Meter-days |
| --- | --- | --- |
| Meters in the source | 2,400 | 878,400 |
| After the rule for the length | 2,400 | 878,400 |
| After the rule for measured hours | 2,400 | 878,400 |
| After the rule for regular use | 2,199 | 804,834 |
| After the rule for copies (final) | 2,166 | 792,756 |

### 1.5 Empty hours

In the records that we kept, 0.011% of the hours had no measured value. We filled each empty hour with a value from the same meter.
We used the same hour and the same weekday of the nearest week with a value.
The column `hours_filled` gives the number of filled hours for each day.
The only filled hour is the hour of the clock change in March.
We then rounded all readings to 0.001 kWh.

### 1.6 Selection of theft meters

1. We selected 10% of the meters at random.
2. We gave each selected meter one theft class. The 12 classes have equal shares.
3. We divided the record of each selected meter into years of 365 days. The last year also has the remaining days.
4. We put one theft period in each year. The length is a random number from 30 to 180 days. The start day is random, but it is not in the first 30 days of the year.
5. We did not change the readings outside the theft periods.

A meter keeps the same theft class in all its years. Each theft period has its own length, start day and parameters.

### 1.7 Theft classes

The symbols are:

- x(t) is the true reading in hour t. The hour t goes from 0 to 23.
- y(t) is the reported reading in hour t.
- mean(x) and max(x) are the mean and the maximum of the 24 true readings of the day.
- a is a reduction factor. It is a random number from 0.2 to 0.8. Each theft period has one value.
- a(t) is a reduction factor with a new random value for each hour.
- W is the peak window. It has four hours in sequence. These are the hours with the highest mean use of the meter in the theft period.

We used these equations for each day of the theft period:

| Class | Name | Equation | Basis |
| --- | --- | --- | --- |
| 1 | Constant reduction | y(t) = a x(t) | [1], [2] |
| 2 | Zero reading in the peak window | y(t) = 0 in W | [2] |
| 3 | Random reduction each hour | y(t) = a(t) x(t) | [2], [3] |
| 4 | Reduction in the peak window | y(t) = a x(t) in W | Adapted from [3] |
| 5 | Random share of the daily mean | y(t) = a(t) mean(x) | [2], [3] |
| 6 | Upper limit | y(t) = min(x(t), a max(x)) | Adapted from [2] |
| 7 | Constant subtraction | y(t) = max(x(t) - a mean(x), 0) | Adapted from [2] |
| 8 | Growing reduction in the day | y(t) = (1 - (1 - a) t / 23) x(t) | This work |
| 9 | Daily mean | y(t) = mean(x) | [3] |
| 10 | Reversed day | y(t) = x(23 - t) | [3] |
| 11 | Peak energy moved to other hours | y(t) = a x(t) in W. The other 20 hours get equal parts of the removed energy | This work |
| 12 | Replay of a low day | y(t) = reading in hour t of the lowest day in the 30 days before the theft | This work |

We rounded the result to 0.001 kWh.
In classes 2 and 4, the readings outside W do not change.
In class 12, we did not use a day with less than 0.2 kWh as the lowest day. If the true day used less energy than the copied day, we kept the true day.
Classes 1 to 8 and class 12 decrease the reported energy.
Classes 9, 10 and 11 keep the daily energy. They decrease the bill only if the price changes during the day.

### 1.8 Labels

- The hourly label is 1 if the theft changed the reading of that hour.
- The daily label is 1 if the theft changed one or more readings of that day.
- The class label is 0 for a normal day. It is 1 to 12 for a day with theft.

Some days in a theft period have no changed reading. For example, a day with no use stays the same. The label of such a day is 0.

### 1.9 Data splits

We divided the meters at random: 70% for training, 15% for validation and 15% for the test.
We did this for each class. Thus, each split has all 12 classes.
A meter is in one split only.

### 1.10 Quality control

A separate script read the CSV files again and compared them with the clean source readings. It did 13 checks:

1. No row is missing or repeated.
2. No reading is empty.
3. No reading changed outside a theft period.
4. The hourly labels are correct.
5. The daily labels are correct.
6. The class labels are correct.
7. The numbers of filled hours are correct.
8. Each meter is in the correct split.
9. The file with all meters has the same readings as the split files.
10. No two meters have the same true readings.
11. Each theft agrees with the equation of its class.
12. Each theft period has the correct place and length. Each theft meter has one theft period in each year.
13. Each class has one or more meters.

The result was zero failures. The file `quality_report/checks.csv` gives the results.

The table shows the number of theft meters and the median effect of each class.
Energy loss is the energy that the meter did not report, as a percentage of the true energy.
Profile change is the sum of the absolute hourly changes, as a percentage of the true energy.

| Class | Training | Validation | Test | Energy loss (%) | Profile change (%) |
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

### 1.11 Baseline models

We trained two models to show that the data is ready for use. One example is one full year (365 days) of one meter. We did not use the remaining days.
A year has theft if one or more of its days have theft.
The task was to find the years with theft. All the years of a meter are in the same split.

- **Gradient boosting:** the input is five numbers for each week. They describe the level and the shape of the use. The model gets them in the sequence of the weeks and in the sequence of their size.
- **Convolutional network:** the input is an image of one year, with one row for each day and one column for each hour.

We used the validation split to set the threshold. The table shows the results for the test split.

| Measure | Gradient boosting | Convolutional network |
| --- | --- | --- |
| training years | 1,520 | 1,520 |
| test years | 328 | 328 |
| ROC AUC | 0.794 | 0.743 |
| average precision | 0.461 | 0.442 |
| F1 | 0.407 | 0.375 |
| precision | 0.611 | 0.75 |
| recall | 0.306 | 0.25 |

We used one random seed. A different seed can change the scores by some hundredths. The test split has only 36 theft meters. Thus, the scores have a large uncertainty.

## 2. Data records

| File | Content |
| --- | --- |
| data/belgium.csv | All meters in one file, without splits |
| data/train.csv | The training meters |
| data/validation.csv | The validation meters |
| data/test.csv | The test meters |
| data/meters.csv | One row for each meter: first day, number of days, split, label and source information |
| data/theft_events.csv | Class, dates and parameters of each theft |
| data/true_readings_of_theft_days.csv | True readings of the days with theft |
| quality_report/ | Results of the quality control |
| baseline_results/ | Results of the two models for each class |
| code/ | Python code |

The file belgium.csv has the same rows as the three split files together. Use the one file or the three split files, but not both.
The file belgium.csv has 792,756 rows.

Each row of these four files is one day of one meter:

| Column | Meaning |
| --- | --- |
| meter_id | Number of the meter |
| date | Local date |
| h00 to h23 | Reported energy in kWh. The column h00 is the hour from 00:00 to 01:00 |
| hours_filled | Number of filled hours, from 0 to 24 |
| theft | Daily label |
| theft_class | Class label, from 0 to 12 |
| y00 to y23 | Hourly labels |

The rows are in the sequence of meter and date. Each meter has all its days, from its first day to its last day.
The file meters.csv also has these columns:

| Column | Meaning |
| --- | --- |
| start_date | First day of the record |
| days | Number of days in the record |
| heat_pump, electric_vehicle, solar_panels | 1 if the source shows this equipment |

## 3. Use of the data

Use only the columns h00 to h23 as the input of a model.
Do not use meter_id, hours_filled, the labels or the theft files as input. They can show the answer.
If you use belgium.csv, keep all the years of a meter in the same split. The column `split` in meters.csv gives our split.
Pandas needs approximately 0.3 GB of memory for belgium.csv. If your computer has less memory, start with validation.csv or read the file in parts.

```python
import pandas as pd

data = pd.read_csv("data/belgium.csv")
hours = [f"h{hour:02d}" for hour in range(24)]

# Machine learning: one row for each day
x_day = data[hours]
y_day = data["theft"]

# Deep learning: one array (years, 365, 24), with full years only
day = data.groupby("meter_id").cumcount()
days = data.groupby("meter_id")["date"].transform("size")
full = data[day < days // 365 * 365]
x_year = full[hours].to_numpy("float32").reshape(-1, 365, 24)
y_year = full["theft"].to_numpy().reshape(-1, 365).max(axis=1)
```

## 4. Limits

- The theft is synthetic. A good result on this dataset does not show that a model can find real theft.
- Some homes in the source could have real theft. We do not know this. Their label is 0.
- We selected the theft rate of 10%, the equal shares and the theft length. These values do not show how frequent real theft is.
- One theft period in each year is also our design. Real theft can continue for more than one year.
- We found no published source for a theft length of 30 to 180 days. One study used 7, 15 and 30 days [4].
- Classes 8, 11 and 12 are designs of this work. Give the results for each class separately.
- The selection rules remove homes with low use and homes with many empty hours.
- A home with solar panels can take no energy from the grid during the day. This is not theft.

## 5. Related datasets

- The SGCC dataset has daily readings for 1,035 days [5]. Its labels come from the electricity company. It does not give the type or the dates of the theft.
- The TDD2022 dataset has hourly readings and six types of synthetic theft [6]. It has 16 types of consumer.
- A study in 2026 looked for open hourly data with theft that inspectors confirmed. It found no such dataset [4].

## 6. Code

You do not need the source files to train the models.
To make the dataset again, do these steps with Python 3.12:

1. Get the source files. The code uses `Fluvius (Belgium)/`: the two folders with the P6269 CSV files.
2. Set `RAW` in `settings.py` to the folder of the source files.
3. Run these commands in the code folder:

```
pip install -r requirements.txt
pytest
python prepare_fluvius.py
python make_dataset.py fluvius
python check_dataset.py fluvius
python train_ml.py fluvius
python train_dl.py fluvius
```

CAUTION: The command `make_dataset.py` replaces the files in the data folder.

The random seed is 2026. You can change the theft rate and the class shares:

```
python make_dataset.py fluvius --rate 0.05 --mix weighted --out ../my_variant
```

## 7. Licence

The Fluvius open data licence lets a user change the data and distribute it again. The user must give the name of Fluvius and the date of the last update. Fluvius did not make, examine or approve this dataset.
We selected meters, made hourly readings, filled empty hours, rounded the values and added synthetic theft.
Our labels and text have the licence CC BY 4.0. The code has the MIT licence.

## 8. Open points

Close these points before you publish the dataset. Then remove this section.

- Names of the authors and their institution.
- Title of the paper that lists the 12 theft classes.
- Theft length: get a source for 30 to 180 days, or select a different length.

## References

1. Jokar, Arianpoo, Leung. Electricity theft detection in AMI using customers' consumption patterns. IEEE Transactions on Smart Grid, 2016. [doi.org/10.1109/TSG.2015.2425222](https://doi.org/10.1109/TSG.2015.2425222)
2. Zheng, Chen, Wang, Kang, Xia. A novel combined data-driven approach for electricity theft detection. IEEE Transactions on Industrial Informatics, 2019. [doi.org/10.1109/TII.2018.2873814](https://doi.org/10.1109/TII.2018.2873814)
3. Kawoosa, Prashar, Faheem, Jha, Khan. Using machine learning ensemble method for detection of energy theft in smart meters. IET Generation, Transmission & Distribution, 2023. [doi.org/10.1049/gtd2.12997](https://doi.org/10.1049/gtd2.12997)
4. Duarte, García Sierra, Rosero García. Interpretable evidence fusion for controlled fraud-episode screening in advanced metering infrastructure. Processes, 2026. [doi.org/10.3390/pr14182904](https://doi.org/10.3390/pr14182904)
5. Zheng, Yang, Niu, Dai, Zhou. Wide and deep convolutional neural networks for electricity-theft detection to secure smart grids. IEEE Transactions on Industrial Informatics, 2018. [doi.org/10.1109/TII.2017.2785963](https://doi.org/10.1109/TII.2017.2785963)
6. Zidi, Mihoub, Mian Qaisar, Krichen, Abu Al-Haija. Theft detection dataset for benchmarking and machine learning based classification in a smart grid environment. Journal of King Saud University - Computer and Information Sciences, 2023. [doi.org/10.1016/j.jksuci.2022.05.007](https://doi.org/10.1016/j.jksuci.2022.05.007)
7. Fluvius. Dataset 1.50: Verbruiksprofielen digitale elektriciteitsmeters, kwartierwaarden voor een volledig jaar. Files for 2024. Last update: 10 November 2026. [Data](https://opendata.fluvius.be/explore/dataset/1_50-verbruiksprofielen-dm-elek-kwartierwaarden-voor-een-volledig-jaar/). [Licence](https://opendata.fluvius.be/p/licentieopendatafluvius/).
