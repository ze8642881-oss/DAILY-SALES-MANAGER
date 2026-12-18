# Manual Backup & Recovery for Unfinished Daily Data

MongoDB Atlas free **M0** clusters do not include automated continuous cloud backups or point-in-time recovery. Every purchase is written to Atlas immediately when saved, so an unfinished day's data is already persisted in the `daily_sessions` and `purchases` collections.

If you need an emergency snapshot before maintenance or want a manual copy of an unfinished day, use `mongodump` from [MongoDB Database Tools](https://www.mongodb.com/docs/database-tools/mongodump/):

## Export `daily_sessions` and `purchases` (plus `products`)

```bash
# Set MONGODB_URI in your shell only (never commit it to Git)
export MONGODB_URI="mongodb+srv://<user>:<password>@<cluster>.mongodb.net/?retryWrites=true&w=majority"

mongodump --uri="$MONGODB_URI" --db=dsm_prod --collection=daily_sessions --out=./backup-$(date +%F)
mongodump --uri="$MONGODB_URI" --db=dsm_prod --collection=purchases --out=./backup-$(date +%F)
mongodump --uri="$MONGODB_URI" --db=dsm_prod --collection=products --out=./backup-$(date +%F)
```

On Windows PowerShell:

```powershell
$env:MONGODB_URI = "mongodb+srv://<user>:<password>@<cluster>.mongodb.net/?retryWrites=true&w=majority"
$stamp = Get-Date -Format "yyyy-MM-dd"
mongodump --uri="$env:MONGODB_URI" --db=dsm_prod --collection=daily_sessions --out=".\backup-$stamp"
mongodump --uri="$env:MONGODB_URI" --db=dsm_prod --collection=purchases --out=".\backup-$stamp"
mongodump --uri="$env:MONGODB_URI" --db=dsm_prod --collection=products --out=".\backup-$stamp"
```

## Restore

```bash
mongorestore --uri="$MONGODB_URI" --db=dsm_prod ./backup-YYYY-MM-DD/dsm_prod
```

> **Note:** Upgrading from Atlas M0 to a paid Atlas tier (M10+) enables automated cloud backups and point-in-time recovery.
