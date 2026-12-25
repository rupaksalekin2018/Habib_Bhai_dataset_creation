# Hourly electricity theft dataset from homes in Uruguay (ECD-UY, synthetic labels)

This dataset is one of three datasets in this work: "Hourly Electricity Theft Datasets from Belgium, Spain and Uruguay with Synthetic Labels".

## Summary

This dataset has the hourly electricity readings of 83,219 homes in Uruguay. The readings are from 1 January 2019 to 6 November 2020. Each home has a record of 1.0 to 1.9 years. The median is 1.5 years.
We added synthetic theft to 8,322 meters (10%). There are 12 classes of theft.
Each meter, each day and each hour has a label. The dataset also has the true readings before the theft.
You can use the dataset to train and compare models that find electricity theft.

The readings come from real homes. The theft is synthetic. We did not find or record real theft.

| Item | Value |
| --- | --- |
| First day | 1 January 2019 |
| Last day | 6 November 2020 |
| Meters | 83,219 |
| Meter-days | 45,047,892 |
| Full years of all meters together | 83,219 |
| Hourly readings | 1,081,149,408 |
| Meters with theft | 8,322 |
| Theft periods | 8,322 |
| Meter-days with theft | 129,580 (0.3%) |
| Unit | kWh for each hour |

## 1. Methodology

### 1.1 Source data

The source is the total household consumption part of the ECD-UY dataset [14, 15]. UTE, the national electricity company of Uruguay, supplied the readings.
The customer file of the source has 110,993 customers. The readings are from January 2019 to November 2020.
It has one reading for each 15 minutes. The unit is kWh.

### 1.2 Part of the source that we used

We used all the months in the source, from January 2019 to November 2020. We used only the homes.
A shop or an office uses electricity in a different way. We kept only the six residential tariffs: TRS, TRD, TRT, TCB, TCBD and TCBT.
The number of meters in the source increased during 2019. Thus, many homes have less than two years of readings.

### 1.3 Hourly readings

We added the four 15-minute readings of each hour.
An hour is measured only if it has all four readings and no reading is negative.
The source uses Unix time. We changed it to local time (UTC-3). Uruguay had no clock change in these years.
The source documents do not say if the time is the start or the end of the 15 minutes. We used it as the end, for two reasons:

- The centre of the night use of street lights is later than solar midnight.
- Homes with a night tariff show a sudden increase at 23:15 more frequently than at 23:00.

### 1.4 Selection of meters

We used these rules in this sequence:

- **Length:** a long gap has seven or more days in sequence without a complete day. The record of a meter is its longest part without a long gap. We kept a meter if its record has 365 days or more.
- **Measured hours:** we kept a meter if 99% or more of the hours in its record were measured.
- **Regular use:** we kept a meter if it used 0.2 kWh or more on 90% or more of the days. This rule removes empty homes.
- **Street lights:** some street lights have a residential tariff. We removed a meter if it used no energy from 11:00 to 15:00 on more than 90% of the days.
- **Copies:** if two meters had the same readings for the full record, we kept only the first meter. We found no such meters in this source.

| Step | Meters | Meter-days |
| --- | --- | --- |
| Homes with readings | 101,276 | 54,728,231 |
| After the rule for the length | 99,491 | 53,848,162 |
| After the rule for measured hours | 98,948 | 53,569,959 |
| After the rule for regular use | 83,297 | 45,090,680 |
| After the rule for street lights | 83,219 | 45,047,892 |
| After the rule for copies (final) | 83,219 | 45,047,892 |

### 1.5 Empty hours

In the records that we kept, 0.34% of the hours had no measured value. We filled each empty hour with a value from the same meter.
We used the same hour and the same weekday of the nearest week with a value.
The column `hours_filled` gives the number of filled hours for each day.
Approximately 90% of the filled hours are on 15 days with a general loss of data. On 3 July 2020, 98% of the meters have filled hours. Remove such days if you do a test on single days.
We then rounded all readings to 0.001 kWh.

### 1.6 Selection of theft meters

1. We selected 10% of the meters at random.
2. We gave each selected meter one theft class. The 12 classes have equal shares.
3. We divided the record of each selected meter into years of 365 days. The last year also has the remaining days.
4. We put one theft period in each year. All the days of a theft period are in sequence.
5. We selected the length of each theft period at random: 7 days (probability 0.40), 15 days (0.35) or 30 days (0.25).
6. We selected the start day at random. Each possible start day of the year has the same probability.
7. The theft does not start in the first 30 days of the year. The home must use 0.2 kWh or more on 90% or more of the days in the theft period. The same rule applies to the 30 days before it. Thus, no theft is in a time when the home is empty.
8. A theft must change the readings on half or more of its days. It must also change 1% or more of the energy. If not, we selected a different start day. For example, a replay has no effect if each day of the home is the same.
9. We did not change the readings outside the theft periods.

The three lengths and their probabilities come from a study with hourly meter readings [10]. That study also used one theft period for each meter and 30 days of readings before it.
In this dataset, each record has one year. Thus, each theft meter has one theft period, as in the study.
A meter keeps the same theft class in all its years. Each theft period has its own length, start day and parameters.

| Length (days) | Theft periods | Share (%) |
| --- | --- | --- |
| 7 | 3,280 | 39.41 |
| 15 | 2,938 | 35.3 |
| 30 | 2,104 | 25.28 |

### 1.7 Theft classes

The symbols are:

- x(t) is the true reading in hour t. The hour t goes from 0 to 23.
- y(t) is the reported reading in hour t.
- mean(x) and max(x) are the mean and the maximum of the 24 true readings of the day.
- a is a reduction factor. It is a random number from 0.2 to 0.8. Each theft period has one value.
- a(t) is a reduction factor with a new random value for each hour.
- W is the peak window. It has four hours in sequence. These are the hours with the highest mean use of the meter in the theft period.

We used these equations for each day of the theft period:

| Class | Name | Equation | Earliest source that we found | Other sources |
| --- | --- | --- | --- | --- |
| 1 | Constant reduction | y(t) = a x(t) | [4] | [1], [2], [3], [5], [6] |
| 2 | Zero reading in the peak window | y(t) = 0 in W | [4] | [1], [2], [3], [5], [6] |
| 3 | Random reduction each hour | y(t) = a(t) x(t) | [4] | [1], [2], [3], [5], [6] |
| 4 | Reduction in the peak window | y(t) = a x(t) in W | [8] | [1], [2], [3] |
| 5 | Random share of the daily mean | y(t) = a(t) mean(x) | [4] | [1], [2], [3], [5], [6] |
| 6 | Upper limit | y(t) = min(x(t), a max(x)) | [6] | [1], [2], [3] |
| 7 | Constant subtraction | y(t) = max(x(t) - a mean(x), 0) | [6] | [1], [2], [3] |
| 8 | Growing reduction in the day | y(t) = (1 - (1 - a) t / 23) x(t) | Adapted from [7] | [1], [2], [3] |
| 9 | Daily mean | y(t) = mean(x) | [4] | [1], [2], [3], [5] |
| 10 | Reversed day | y(t) = x(23 - t) | [4] | [1], [2], [3], [5] |
| 11 | Peak energy moved to other hours | y(t) = a x(t) in W. The other 20 hours get equal parts of the removed energy | [1]. Idea from [9] | [2], [3] |
| 12 | Replay of a low day | y(t) = reading in hour t of the lowest day in the 30 days before the theft | This work. Idea from [13] | None |

Reference [1] is a review of theft models. References [2] and [3] give the equations of classes 1 to 11 in the same sequence. Reference [2] tells that its equations come from [1].

We read the equations in references [2], [3], [5], [6] and [8]. We could not read the full text of references [1], [4] and [7]. For these three, we used the papers that cite them:

- Reference [2] gives the 11 equations of [1], with some changes.
- Reference [5] gives the six equations of [4].
- Reference [2] tells that the growing reduction comes from [7].

The sources do not use the same details. We made these decisions:

- **Peak window (classes 2, 4 and 11):** reference [3] uses a random part of the day with more than four hours for class 2. We always use the four hours with the highest use.
- **Limit (class 6) and subtraction (class 7):** reference [3] uses a random value. We calculate it from the maximum or the mean of the day. Thus, the value agrees with the size of the home.
- **Growing reduction (class 8):** in the sources, the reduction grows until it gets to a maximum. Our reduction grows in a straight line from hour 0 to hour 23. It starts again each day.
- **Replay (class 12):** a survey shows that an attacker can send old readings again [13]. We found no published equation for this type. The equation is our definition.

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
11. Each theft agrees with the equation of its class and changes sufficient days and energy.
12. Each theft period has the correct place and length, and the home has regular use. Each theft meter has one theft period in each year.
13. Each class has one or more meters.

The result was zero failures. The file `quality_report/checks.csv` gives the results.

The table shows the number of theft meters and the median effect of each class.
Energy loss is the energy that the meter did not report, as a percentage of the true energy.
Profile change is the sum of the absolute hourly changes, as a percentage of the true energy.

| Class | Training | Validation | Test | Energy loss (%) | Profile change (%) |
| --- | --- | --- | --- | --- | --- |
| 1 | 486 | 104 | 104 | 50.6 | 50.6 |
| 2 | 486 | 104 | 104 | 27.46 | 27.46 |
| 3 | 486 | 104 | 104 | 50.04 | 50.04 |
| 4 | 486 | 104 | 104 | 13.01 | 13.01 |
| 5 | 486 | 104 | 104 | 50.06 | 62.54 |
| 6 | 486 | 104 | 104 | 16.92 | 16.92 |
| 7 | 485 | 104 | 104 | 43.11 | 43.11 |
| 8 | 485 | 104 | 104 | 29.36 | 29.36 |
| 9 | 485 | 104 | 104 | 0.0 | 60.59 |
| 10 | 485 | 104 | 104 | 0.0 | 83.97 |
| 11 | 485 | 104 | 104 | 0.0 | 28.35 |
| 12 | 485 | 104 | 104 | 41.55 | 62.21 |

### 1.11 Baseline models

We trained two models to show that the data is ready for use. One example is one week of one meter. The task was to find the weeks with theft.
We used the first 52 weeks of each full year. A week has theft if four or more of its days have theft. Approximately 0.3% of the test weeks have theft.
All the weeks of a meter are in the same split. The two models can use all the weeks of the same year. Thus, they examine a full year after it ends. They do not find a theft on its first day.

- **Gradient boosting:** the input is 54 numbers for each week. They compare the mean day of the week with the usual day of the same meter in the same year. They also describe the shape of the day.
- **Convolutional network:** the input is an image of one year, with one row for each day and one column for each hour. The output is one score for each week.

We used the validation split to set the threshold. The table shows the results for the test split. We used a random sample of 10,000 meters from each split.

| Measure | Gradient boosting | Convolutional network |
| --- | --- | --- |
| training weeks | 520,000 | 520,000 |
| test weeks | 520,000 | 520,000 |
| test weeks with theft | 1,490 | 1,490 |
| ROC AUC | 0.865 | 0.88 |
| average precision | 0.215 | 0.189 |
| F1 | 0.281 | 0.243 |
| precision | 0.479 | 0.278 |
| recall | 0.199 | 0.215 |

A model that gives random scores has a ROC AUC of 0.5. Its average precision is equal to the share of weeks with theft (0.003).
We used one random seed. A different seed can change the scores by some hundredths.

## 2. Data records

| File | Content |
| --- | --- |
| data/uruguay.csv | All meters in one file, without splits |
| data/train.csv | The training meters |
| data/validation.csv | The validation meters |
| data/test.csv | The test meters |
| data/meters.csv | One row for each meter: first day, number of days, split, label and source information |
| data/theft_events.csv | Class, dates and parameters of each theft |
| data/true_readings_of_theft_days.csv | True readings of the days with theft |
| quality_report/ | Results of the quality control, and the checksums of the files |
| baseline_results/ | Results of the two models for each class |
| code/ | Python code |

The file uruguay.csv has the same rows as the three split files together. Use the one file or the three split files, but not both.
The file uruguay.csv has 45,047,892 rows. A spreadsheet program cannot open all the rows. Use Python, R or a database.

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
| tariff | UTE tariff code |
| contract_power_kw | Contract power in kW |

## 3. Use of the data

Use only the columns h00 to h23 as the input of a model.
Do not use meter_id, hours_filled, the labels or the theft files as input. They can show the answer.
If you use uruguay.csv, keep all the years of a meter in the same split. The column `split` in meters.csv gives our split.
Pandas needs approximately 19.1 GB of memory for uruguay.csv. If your computer has less memory, start with validation.csv or read the file in parts.

```python
import pandas as pd

data = pd.read_csv("data/uruguay.csv")
hours = [f"h{hour:02d}" for hour in range(24)]

# Machine learning: one row for each day
x_day = data[hours]
y_day = data["theft"]

# Deep learning: one array (years, 364, 24) and one label for each week
day = data.groupby("meter_id").cumcount()
days = data.groupby("meter_id")["date"].transform("size")
full = data[(day < days // 365 * 365) & (day % 365 < 364)]
x_year = full[hours].to_numpy("float32").reshape(-1, 364, 24)
y_week = full["theft"].to_numpy().reshape(-1, 52, 7).sum(axis=2) >= 4
```

## 4. Limits

- The theft is synthetic. A good result on this dataset does not show that a model can find real theft.
- Some homes in the source could have real theft. We do not know this. Their label is 0.
- We selected the theft rate of 10% and the equal shares of the classes. These values do not show how frequent real theft is.
- The theft lengths come from a different synthetic study [10]. They are not measurements of real theft. Real theft can continue for months or years.
- Only 0.3% of the days have theft. Do not use accuracy as the only measure. A model that finds no theft has an accuracy of more than 99%.
- Class 12 is our definition, and class 8 is an adaptation. Give the results for each class separately.
- Classes 9, 10 and 11 do not decrease the energy. If the price is the same all day, they are not theft.
- The selection rules remove homes with low use and homes with many empty hours.
- The time of the readings is not certain. If the source time is the start of the 15 minutes, our readings are 15 minutes early.
- The readings include the COVID-19 pandemic. The pandemic can change the use of electricity.

## 5. Related datasets

- The SGCC dataset has daily readings for 1,035 days [11]. Its labels come from the electricity company. It does not give the type or the dates of the theft.
- The TDD2022 dataset has hourly readings and six types of synthetic theft [12]. It has 16 types of consumer.
- A study in 2026 looked for an open dataset with hourly readings, inspection results and confirmed theft dates. It found no such dataset [10].

## 6. Code

You do not need the source files to train the models. The code uses Python 3.12.
To make the dataset again and to get the same files, do these steps:

1. Install the packages: `pip install -r requirements.txt`
2. Get the source files. The file `code/sources.csv` gives the name, the download page and the checksum of each file. Do not extract them.
3. Set `RAW` in `code/settings.py` to the folder that has the source files.
4. Run this command in the code folder: `python run.py uruguay`

CAUTION: The command replaces the files in the data folder.

The command does all the steps in sequence:

| Step | Script | Task |
| --- | --- | --- |
| 1 | check_sources.py | Finds missing or different source files |
| 2 | prepare_uruguay.py | Makes clean hourly readings |
| 3 | make_dataset.py | Adds the theft and writes the CSV files |
| 4 | check_dataset.py | Does the 13 checks |
| 5 | checksums.py | Compares the CSV files with the published files |
| 6 | train_ml.py | Trains the gradient boosting model |
| 7 | train_dl.py | Trains the convolutional network |

Step 5 must show "identical" for each file. The random seed is 2026.
The scores of step 7 can change by a small quantity on a different computer.
The tests of the theft equations start with the command `pytest`.

You can also change the theft rate and the class shares. This command writes the files to a different folder:

```
python make_dataset.py uruguay --rate 0.05 --mix weighted --out ../my_variant
```

## 7. Licence

The source has the licence CC0. This licence lets a user change the data and distribute it again. We cite the source as good practice.
We selected meters, made hourly readings, filled empty hours, rounded the values and added synthetic theft.
Our labels and text have the licence CC BY 4.0. The code has the MIT licence.

## References

1. Chuwa, Wang. A review of non-technical loss attack models and detection methods in the smart grid. Electric Power Systems Research, 2021. [doi.org/10.1016/j.epsr.2021.107415](https://doi.org/10.1016/j.epsr.2021.107415)
2. Souza, Gouveia, Ferreira, de Lima Neta, Nóbrega Neto, da Silva Lira, Torres, de Aquino. Detection of non-technical losses on a smart distribution grid based on artificial intelligence models. Energies, 2024. [doi.org/10.3390/en17071729](https://doi.org/10.3390/en17071729)
3. Qi, Li, Luo, Zheng, Shao. Deep semi-supervised electricity theft detection in AMI for sustainable and secure smart grids. Sustainable Energy, Grids and Networks, 2023. [doi.org/10.1016/j.segan.2023.101219](https://doi.org/10.1016/j.segan.2023.101219)
4. Jokar, Arianpoo, Leung. Electricity theft detection in AMI using customers' consumption patterns. IEEE Transactions on Smart Grid, 2016. [doi.org/10.1109/TSG.2015.2425222](https://doi.org/10.1109/TSG.2015.2425222)
5. Nabil, Ismail, Mahmoud, Shahin, Qaraqe, Serpedin. Deep recurrent electricity theft detection in AMI networks with random tuning of hyper-parameters. International Conference on Pattern Recognition, 2018. [doi.org/10.1109/ICPR.2018.8545748](https://doi.org/10.1109/ICPR.2018.8545748)
6. Zheng, Chen, Wang, Kang, Xia. A novel combined data-driven approach for electricity theft detection. IEEE Transactions on Industrial Informatics, 2019. [doi.org/10.1109/TII.2018.2873814](https://doi.org/10.1109/TII.2018.2873814)
7. Messinis, Rigas, Hatziargyriou. A hybrid method for non-technical loss detection in smart distribution grids. IEEE Transactions on Smart Grid, 2019. [doi.org/10.1109/TSG.2019.2896381](https://doi.org/10.1109/TSG.2019.2896381)
8. Punmiya, Choe. ToU pricing-based dynamic electricity theft detection in smart grid using gradient boosting classifier. Applied Sciences, 2021. [doi.org/10.3390/app11010401](https://doi.org/10.3390/app11010401)
9. Badrinath Krishna, Lee, Weaver, Iyer, Sanders. F-DETA: a framework for detecting electricity theft attacks in smart grids. IEEE/IFIP International Conference on Dependable Systems and Networks, 2016. [doi.org/10.1109/DSN.2016.44](https://doi.org/10.1109/DSN.2016.44)
10. Duarte, García Sierra, Rosero García. Interpretable evidence fusion for controlled fraud-episode screening in advanced metering infrastructure. Processes, 2026. [doi.org/10.3390/pr14182904](https://doi.org/10.3390/pr14182904)
11. Zheng, Yang, Niu, Dai, Zhou. Wide and deep convolutional neural networks for electricity-theft detection to secure smart grids. IEEE Transactions on Industrial Informatics, 2018. [doi.org/10.1109/TII.2017.2785963](https://doi.org/10.1109/TII.2017.2785963)
12. Zidi, Mihoub, Mian Qaisar, Krichen, Abu Al-Haija. Theft detection dataset for benchmarking and machine learning based classification in a smart grid environment. Journal of King Saud University - Computer and Information Sciences, 2023. [doi.org/10.1016/j.jksuci.2022.05.007](https://doi.org/10.1016/j.jksuci.2022.05.007)
13. Xia, Xiao, Liang, Cui. Detection methods in smart meters for electricity thefts: a survey. Proceedings of the IEEE, 2022. [doi.org/10.1109/JPROC.2021.3139754](https://doi.org/10.1109/JPROC.2021.3139754)
14. ECD-UY, 2021. [doi.org/10.6084/m9.figshare.c.5428608.v1](https://doi.org/10.6084/m9.figshare.c.5428608.v1)
15. Chavat, Nesmachnow, Graneri, Alvez. ECD-UY, detailed household electricity consumption dataset of Uruguay. Scientific Data, 2022. [doi.org/10.1038/s41597-022-01122-x](https://doi.org/10.1038/s41597-022-01122-x)
