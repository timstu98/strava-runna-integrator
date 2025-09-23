1. Make tcx_generator.py do heart rate data too.
2. Add test to make it work for an exampl run
3. See if it works for a suite of activities

Testing method as follows:

1. Check it is a valid tcx using garmin xsd schema:

```
import xmlschema

schema = xmlschema.XMLSchema("TrainingCenterDatabasev2.xsd")
schema.validate("my_activity.tcx")  # raises if invalid
```

    1a. Add this into an automated test, and prepare data for next test

2. Use a desktop app to see the map + HR graph and other data
3. Test a few activities on strava
4. GOOD TO GO

Once the above is done, just go through carefully and check everything seems to be working.
See if there is a way I can back-up strava information.
