# Hourly electricity theft dataset from Belgian homes (Fluvius, synthetic labels)

This dataset is one of three datasets in this work: "Hourly Electricity Theft Datasets from Belgium, Spain and Uruguay with Synthetic Labels".

## Summary

This dataset has the hourly electricity readings of 2,166 homes in Flanders, Belgium. Each home has one full year of readings, from 1 January 2024 to 31 December 2024.
We added synthetic theft to 1%, 2%, 5%, 10%, 15%, 20%, 25% and 30% of the meters. There are 12 classes of theft.
For each percentage, there are two class mixes: equal shares (uniform) and unequal shares (nonuniform). Thus, the dataset has 16 variants.
Each meter, each day and each hour has a label. The dataset also has the true readings before the theft.
You can use the dataset to train and compare models that find electricity theft.

The readings come from real homes. The theft is synthetic. We did not find or record real theft.

The reference variant has theft in 10% of the meters and equal shares of the classes. The table gives its values.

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
| Meter-days with theft | 3,138 (0.4%) |
| Unit | kWh for each hour |

## 1. Methodology

### 1.1 Source data

The source is the open dataset 1.50 of Fluvius [14]. Fluvius operates the distribution network in Flanders, Belgium.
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

This section describes the reference variant. Section 1.10 describes the other variants.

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
| 7 | 99 | 45.62 |
| 15 | 72 | 33.18 |
| 30 | 46 | 21.2 |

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

### 1.10 Variants

A variant has a percentage of theft meters and a class mix. The mixes have these shares:

| Class | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Uniform (%) | 8.33 | 8.33 | 8.33 | 8.33 | 8.33 | 8.33 | 8.33 | 8.33 | 8.33 | 8.33 | 8.33 | 8.33 |
| Nonuniform (%) | 20 | 14 | 13 | 12 | 5 | 8 | 7 | 6 | 4 | 3 | 5 | 3 |

The nonuniform shares are our assumption. We found no published study that gives the shares of these 12 classes. The shares do not show how frequent each type of real theft is.

We made the variants with these rules:

1. We put the theft meters in one fixed sequence. The theft meters of the reference variant are first. We then added normal meters at random.
2. A variant uses the first meters of this sequence. Thus, a meter with theft at 1% also has theft at 2%, 5% and all the higher percentages.
3. The first 12 theft meters have one meter for each class. The next meter goes to the class with the largest difference between its target and its number of meters. Thus, the number of meters in a class differs from its target by one or less.
4. The split of each meter is the same in all the variants. We added the meters such that 70% of them are in the training split, 15% in validation and 15% in the test.
5. In the uniform mix, a meter keeps its class, its theft periods and its factors in all the variants.
6. The two mixes have the same theft meters at the same percentage. A theft period has the same days and the same factor in the two mixes. But if the new class has no sufficient effect on these days, we selected a different start day.
7. Some classes do not change the readings of a home that uses the same energy in each hour. We did not add such homes as theft meters. We found none in this source.

You can thus compare two variants and change only one property: the percentage or the class mix.

| Theft meters (%) | Theft meters | Training | Validation | Test | Theft periods | Days with theft, uniform | Days with theft, nonuniform |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 22 | 16 | 3 | 3 | 22 | 386 | 386 |
| 2 | 43 | 31 | 6 | 6 | 43 | 648 | 650 |
| 5 | 108 | 76 | 16 | 16 | 108 | 1,625 | 1,631 |
| 10 | 217 | 156 | 25 | 36 | 217 | 3,138 | 3,147 |
| 15 | 325 | 228 | 49 | 48 | 325 | 4,745 | 4,757 |
| 20 | 433 | 303 | 65 | 65 | 433 | 6,445 | 6,464 |
| 25 | 542 | 380 | 81 | 81 | 542 | 8,224 | 8,225 |
| 30 | 650 | 455 | 98 | 97 | 650 | 9,781 | 9,787 |

Each variant has all 12 classes. But at a low percentage, a split has few theft meters. Thus, some classes are not in some splits:

| Variant | Not in training | Not in validation | Not in test |
| --- | --- | --- | --- |
| 1% uniform | 11 | 1, 2, 3, 6, 7, 8, 9, 10, 12 | 2, 3, 4, 5, 8, 9, 10, 11, 12 |
| 1% nonuniform | 11 | 1, 2, 5, 6, 7, 8, 9, 10, 12 | 3, 4, 5, 7, 8, 9, 10, 11, 12 |
| 2% uniform | None | 2, 3, 6, 8, 9, 10 | 4, 5, 9, 10, 11, 12 |
| 2% nonuniform | None | 5, 6, 8, 9, 10, 12 | 7, 8, 9, 10, 11, 12 |
| 5% nonuniform | None | 12 | 10, 12 |

All the other variants have all 12 classes in each split. Do not calculate results for each class with the variants in this table.

### 1.11 Quality control

A separate script read the CSV files again and compared them with the clean source readings. It did 17 checks for each of the 16 variants:

1. No row is missing or repeated.
2. No reading is empty.
3. No reading changed outside a theft period.
4. The hourly labels are correct.
5. The daily labels are correct.
6. The class labels are correct.
7. The numbers of filled hours are correct.
8. Each meter is in the correct split.
9. The different files have the same readings. For the reference variant, this includes the full file and the split files.
10. No two meters have the same true readings.
11. Each theft agrees with the equation of its class and changes sufficient days and energy.
12. Each theft period has the correct place and length, and the home has regular use. Each theft meter has one theft period in each year.
13. Each class has one or more meters.
14. The number of theft meters agrees with the percentage.
15. The number of meters in each class agrees with the class mix.
16. The theft meters are also theft meters at the next higher percentage.
17. The two mixes have the same theft meters.

The result was zero failures. The file `quality_report/checks.csv` gives the results of each variant.
We also put four errors in the files to test the script. The script found all four errors.

The table shows the number of theft meters and the median effect of each class in the reference variant. The file `metadata/variant_classes.csv` gives these values for all the variants.
Energy loss is the energy that the meter did not report, as a percentage of the true energy.
Profile change is the sum of the absolute hourly changes, as a percentage of the true energy.

| Class | Training | Validation | Test | Energy loss (%) | Profile change (%) |
| --- | --- | --- | --- | --- | --- |
| 1 | 13 | 3 | 3 | 55.4 | 55.4 |
| 2 | 13 | 2 | 3 | 29.8 | 29.8 |
| 3 | 13 | 2 | 3 | 50.02 | 50.02 |
| 4 | 13 | 2 | 3 | 16.63 | 16.63 |
| 5 | 13 | 2 | 3 | 49.69 | 65.71 |
| 6 | 13 | 2 | 3 | 20.84 | 20.84 |
| 7 | 13 | 2 | 3 | 35.28 | 35.28 |
| 8 | 13 | 2 | 3 | 22.97 | 22.97 |
| 9 | 13 | 2 | 3 | 0.0 | 76.31 |
| 10 | 13 | 2 | 3 | 0.0 | 96.98 |
| 11 | 13 | 2 | 3 | 0.0 | 30.67 |
| 12 | 13 | 2 | 3 | 57.3 | 63.53 |

### 1.12 Baseline models

We trained two models on the reference variant to show that the data is ready for use. We did not train models on the other variants. One example is one week of one meter. The task was to find the weeks with theft.
We used the first 52 weeks of each full year. A week has theft if four or more of its days have theft. Approximately 0.4% of the test weeks have theft.
All the weeks of a meter are in the same split. The two models can use all the weeks of the same year. Thus, they examine a full year after it ends. They do not find a theft on its first day.

- **Gradient boosting:** the input is 54 numbers for each week. They compare the mean day of the week with the usual day of the same meter in the same year. They also describe the shape of the day.
- **Convolutional network:** the input is an image of one year, with one row for each day and one column for each hour. The output is one score for each week.

We used the validation split to set the threshold. The table shows the results for the test split.

| Measure | Gradient boosting | Convolutional network |
| --- | --- | --- |
| training weeks | 79,040 | 79,040 |
| test weeks | 17,056 | 17,056 |
| test weeks with theft | 64 | 64 |
| ROC AUC | 0.842 | 0.815 |
| average precision | 0.254 | 0.069 |
| F1 | 0.317 | 0.114 |
| precision | 0.722 | 0.208 |
| recall | 0.203 | 0.078 |

A model that gives random scores has a ROC AUC of 0.5. Its average precision is equal to the share of weeks with theft (0.004).
We used one random seed. A different seed can change the scores by some hundredths. The test split has only 36 theft meters. Thus, the scores have a large uncertainty.

## 2. Data records

```
SynElecTh/
  README.md                       description of the full work
  metadata/                       sources, classes, class shares, summary of all variants
  sources/
    Fluvius_Belgium/
      README.md                   this file
      original/source_files.csv   download page and checksum of each original file
      standardized/load_profiles.csv
      metadata/                   settings, splits, summary of the variants
      variants/
        fraud_01pct/
          uniform/
          nonuniform/
        fraud_02pct/ to fraud_30pct/   the same two folders
      quality_report/             results of the checks, checksums
      baseline_results/           results of the two models
  code/                           Python code
```

The file load_profiles.csv has the true readings of all the meters. It has 792,756 rows.
Each variant folder has these files:

| File | Content |
| --- | --- |
| meters.csv | One row for each meter: first day, number of days, split, label and source information |
| theft_events.csv | Class, dates and parameters of each theft period |
| theft_days.csv | Reported readings and labels of the days that the theft changed |
| true_readings_of_theft_days.csv | True readings of the same days |

All the other days of a variant are the same as in load_profiles.csv. We did not store them again, because 16 full copies are very large.
The folder of the reference variant (`fraud_10pct/uniform`) also has the full files:

| File | Content |
| --- | --- |
| belgium.csv | All meters in one file, without splits |
| train.csv, validation.csv, test.csv | The meters of each split |

To make the full files of a different variant, run this command in the code folder:

```
python make_full_files.py fluvius --rate 5 --mix nonuniform
```

The file belgium.csv has the same rows as the three split files together. Use the one file or the three split files, but not both.

Each row of the full files and of theft_days.csv is one day of one meter:

| Column | Meaning |
| --- | --- |
| meter_id | Number of the meter |
| date | Local date |
| h00 to h23 | Reported energy in kWh. The column h00 is the hour from 00:00 to 01:00 |
| hours_filled | Number of filled hours, from 0 to 24 |
| theft | Daily label |
| theft_class | Class label, from 0 to 12 |
| y00 to y23 | Hourly labels |

The file load_profiles.csv has the same columns, but without the labels.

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

Run this example in the folder `variants/fraud_10pct/uniform`:

```python
import pandas as pd

data = pd.read_csv("belgium.csv")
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
- We selected the percentages of theft meters and the shares of the classes. These values do not show how frequent real theft is.
- The percentage is the share of meters with theft. It is not the share of days with theft.
- The variants have the same homes. Do not put different variants together to get more homes.
- The theft lengths come from a different synthetic study [10]. They are not measurements of real theft. Real theft can continue for months or years.
- Only 0.05% to 1.2% of the days have theft. Do not use accuracy as the only measure. A model that finds no theft has an accuracy of more than 98%.
- Class 12 is our definition, and class 8 is an adaptation. Give the results for each class separately.
- Classes 9, 10 and 11 do not decrease the energy. If the price is the same all day, they are not theft.
- The selection rules remove homes with low use and homes with many empty hours.
- A home with solar panels can take no energy from the grid during the day. This is not theft.

## 5. Related datasets

- The SGCC dataset has daily readings for 1,035 days [11]. Its labels come from the electricity company. It does not give the type or the dates of the theft.
- The TDD2022 dataset has hourly readings and six types of synthetic theft [12]. It has 16 types of consumer.
- A study in 2026 looked for an open dataset with hourly readings, inspection results and confirmed theft dates. It found no such dataset [10].

## 6. Code

You do not need the source files to train the models. The code uses Python 3.12.
To make the dataset again and to get the same files, do these steps:

1. Install the packages: `pip install -r requirements.txt`
2. Get the source files. The file `original/source_files.csv` gives the name, the download page and the checksum of each file. Extract the two zip files.
3. Set `RAW` in `code/settings.py` to the folder that has the source files.
4. Run this command in the code folder: `python run.py fluvius`

CAUTION: The command replaces the files in the folders `standardized`, `metadata` and `variants`.

The command does all the steps in sequence:

| Step | Script | Task |
| --- | --- | --- |
| 1 | check_sources.py | Finds missing or different source files |
| 2 | prepare_fluvius.py | Makes clean hourly readings |
| 3 | make_dataset.py | Adds the theft and writes the 16 variants |
| 4 | make_full_files.py | Writes the full files of the reference variant |
| 5 | check_dataset.py | Does the 17 checks for each variant |
| 6 | make_metadata.py | Writes the tables in the metadata folders |
| 7 | checksums.py | Compares the CSV files with the published files |
| 8 | train_ml.py | Trains the gradient boosting model |
| 9 | train_dl.py | Trains the convolutional network |

Step 7 must show "identical" for each file. The random seed is 2026.
The scores of step 9 can change by a small quantity on a different computer.
The tests of the code start with the command `pytest`.

To train a model on a different variant, first make its full files. Then use the same options:

```
python make_full_files.py fluvius --rate 5 --mix nonuniform
python train_ml.py fluvius --rate 5 --mix nonuniform
```

The theft percentages and the class shares are in `code/settings.py`.

## 7. Licence

The Fluvius open data licence lets a user change the data and distribute it again. The user must give the name of Fluvius and the date of the last update. Fluvius did not make, examine or approve this dataset.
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
14. Fluvius. Dataset 1.50: Verbruiksprofielen digitale elektriciteitsmeters, kwartierwaarden voor een volledig jaar. Files for 2024. Last update: 10 November 2026. [Data](https://opendata.fluvius.be/explore/dataset/1_50-verbruiksprofielen-dm-elek-kwartierwaarden-voor-een-volledig-jaar/). [Licence](https://opendata.fluvius.be/p/licentieopendatafluvius/).
