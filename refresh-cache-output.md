# refresh-cache output Schema

```txt
http://schema.nethserver.org/betterrepo/refresh-cache-output.json
```

Output schema of BetterRepo refresh-cache action

| Abstract            | Extensible | Status         | Identifiable | Custom Properties | Additional Properties | Access Restrictions | Defined In                                                                               |
| :------------------ | :--------- | :------------- | :----------- | :---------------- | :-------------------- | :------------------ | :--------------------------------------------------------------------------------------- |
| Can be instantiated | No         | Unknown status | No           | Forbidden         | Allowed               | none                | [refresh-cache-output.json](betterrepo/refresh-cache-output.json "open original schema") |

## refresh-cache output Type

`object` ([refresh-cache output](refresh-cache-output.md))

# refresh-cache output Properties

| Property                      | Type      | Required | Nullable       | Defined by                                                                                                                                                           |
| :---------------------------- | :-------- | :------- | :------------- | :------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| [deleted_keys](#deleted_keys) | `integer` | Required | cannot be null | [refresh-cache output](refresh-cache-output-properties-deleted_keys.md "http://schema.nethserver.org/betterrepo/refresh-cache-output.json#/properties/deleted_keys") |

## deleted_keys



`deleted_keys`

* is required

* Type: `integer`

* cannot be null

* defined in: [refresh-cache output](refresh-cache-output-properties-deleted_keys.md "http://schema.nethserver.org/betterrepo/refresh-cache-output.json#/properties/deleted_keys")

### deleted_keys Type

`integer`

### deleted_keys Constraints

**minimum**: the value of this number must greater than or equal to: `0`
