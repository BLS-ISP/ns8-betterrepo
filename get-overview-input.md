# get-overview input Schema

```txt
http://schema.nethserver.org/betterrepo/get-overview-input.json
```

Input schema of BetterRepo get-overview action

| Abstract            | Extensible | Status         | Identifiable | Custom Properties | Additional Properties | Access Restrictions | Defined In                                                                           |
| :------------------ | :--------- | :------------- | :----------- | :---------------- | :-------------------- | :------------------ | :----------------------------------------------------------------------------------- |
| Can be instantiated | No         | Unknown status | No           | Forbidden         | Forbidden             | none                | [get-overview-input.json](betterrepo/get-overview-input.json "open original schema") |

## get-overview input Type

`object` ([get-overview input](get-overview-input.md))

# get-overview input Properties

| Property                            | Type      | Required | Nullable       | Defined by                                                                                                                                                           |
| :---------------------------------- | :-------- | :------- | :------------- | :------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| [include_catalog](#include_catalog) | `boolean` | Optional | cannot be null | [get-overview input](get-overview-input-properties-include_catalog.md "http://schema.nethserver.org/betterrepo/get-overview-input.json#/properties/include_catalog") |
| [force_refresh](#force_refresh)     | `boolean` | Optional | cannot be null | [get-overview input](get-overview-input-properties-force_refresh.md "http://schema.nethserver.org/betterrepo/get-overview-input.json#/properties/force_refresh")     |

## include_catalog



`include_catalog`

* is optional

* Type: `boolean`

* cannot be null

* defined in: [get-overview input](get-overview-input-properties-include_catalog.md "http://schema.nethserver.org/betterrepo/get-overview-input.json#/properties/include_catalog")

### include_catalog Type

`boolean`

### include_catalog Default Value

The default value is:

```json
true
```

## force_refresh



`force_refresh`

* is optional

* Type: `boolean`

* cannot be null

* defined in: [get-overview input](get-overview-input-properties-force_refresh.md "http://schema.nethserver.org/betterrepo/get-overview-input.json#/properties/force_refresh")

### force_refresh Type

`boolean`

### force_refresh Default Value

The default value is:

```json
false
```
