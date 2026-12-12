# get-configuration output Schema

```txt
http://schema.nethserver.org/betterrepo/get-configuration-output.json
```

Output schema of BetterRepo get-configuration action

| Abstract            | Extensible | Status         | Identifiable | Custom Properties | Additional Properties | Access Restrictions | Defined In                                                                                       |
| :------------------ | :--------- | :------------- | :----------- | :---------------- | :-------------------- | :------------------ | :----------------------------------------------------------------------------------------------- |
| Can be instantiated | No         | Unknown status | No           | Forbidden         | Allowed               | none                | [get-configuration-output.json](betterrepo/get-configuration-output.json "open original schema") |

## get-configuration output Type

`object` ([get-configuration output](get-configuration-output.md))

# get-configuration output Properties

| Property                                            | Type      | Required | Nullable       | Defined by                                                                                                                                                                                             |
| :-------------------------------------------------- | :-------- | :------- | :------------- | :----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| [catalog_enabled](#catalog_enabled)                 | `boolean` | Required | cannot be null | [get-configuration output](get-configuration-output-properties-catalog_enabled.md "http://schema.nethserver.org/betterrepo/get-configuration-output.json#/properties/catalog_enabled")                 |
| [catalog_url](#catalog_url)                         | `string`  | Required | cannot be null | [get-configuration output](get-configuration-output-properties-catalog_url.md "http://schema.nethserver.org/betterrepo/get-configuration-output.json#/properties/catalog_url")                         |
| [default_catalog_url](#default_catalog_url)         | `string`  | Required | cannot be null | [get-configuration output](get-configuration-output-properties-default_catalog_url.md "http://schema.nethserver.org/betterrepo/get-configuration-output.json#/properties/default_catalog_url")         |
| [cve_enabled](#cve_enabled)                         | `boolean` | Required | cannot be null | [get-configuration output](get-configuration-output-properties-cve_enabled.md "http://schema.nethserver.org/betterrepo/get-configuration-output.json#/properties/cve_enabled")                         |
| [cve_url](#cve_url)                                 | `string`  | Required | cannot be null | [get-configuration output](get-configuration-output-properties-cve_url.md "http://schema.nethserver.org/betterrepo/get-configuration-output.json#/properties/cve_url")                                 |
| [default_cve_url](#default_cve_url)                 | `string`  | Required | cannot be null | [get-configuration output](get-configuration-output-properties-default_cve_url.md "http://schema.nethserver.org/betterrepo/get-configuration-output.json#/properties/default_cve_url")                 |
| [show_testing_by_default](#show_testing_by_default) | `boolean` | Required | cannot be null | [get-configuration output](get-configuration-output-properties-show_testing_by_default.md "http://schema.nethserver.org/betterrepo/get-configuration-output.json#/properties/show_testing_by_default") |
| [auto_pin_on_install](#auto_pin_on_install)         | `boolean` | Required | cannot be null | [get-configuration output](get-configuration-output-properties-auto_pin_on_install.md "http://schema.nethserver.org/betterrepo/get-configuration-output.json#/properties/auto_pin_on_install")         |

## catalog_enabled



`catalog_enabled`

* is required

* Type: `boolean`

* cannot be null

* defined in: [get-configuration output](get-configuration-output-properties-catalog_enabled.md "http://schema.nethserver.org/betterrepo/get-configuration-output.json#/properties/catalog_enabled")

### catalog_enabled Type

`boolean`

## catalog_url



`catalog_url`

* is required

* Type: `string`

* cannot be null

* defined in: [get-configuration output](get-configuration-output-properties-catalog_url.md "http://schema.nethserver.org/betterrepo/get-configuration-output.json#/properties/catalog_url")

### catalog_url Type

`string`

## default_catalog_url



`default_catalog_url`

* is required

* Type: `string`

* cannot be null

* defined in: [get-configuration output](get-configuration-output-properties-default_catalog_url.md "http://schema.nethserver.org/betterrepo/get-configuration-output.json#/properties/default_catalog_url")

### default_catalog_url Type

`string`

## cve_enabled



`cve_enabled`

* is required

* Type: `boolean`

* cannot be null

* defined in: [get-configuration output](get-configuration-output-properties-cve_enabled.md "http://schema.nethserver.org/betterrepo/get-configuration-output.json#/properties/cve_enabled")

### cve_enabled Type

`boolean`

## cve_url



`cve_url`

* is required

* Type: `string`

* cannot be null

* defined in: [get-configuration output](get-configuration-output-properties-cve_url.md "http://schema.nethserver.org/betterrepo/get-configuration-output.json#/properties/cve_url")

### cve_url Type

`string`

## default_cve_url



`default_cve_url`

* is required

* Type: `string`

* cannot be null

* defined in: [get-configuration output](get-configuration-output-properties-default_cve_url.md "http://schema.nethserver.org/betterrepo/get-configuration-output.json#/properties/default_cve_url")

### default_cve_url Type

`string`

## show_testing_by_default



`show_testing_by_default`

* is required

* Type: `boolean`

* cannot be null

* defined in: [get-configuration output](get-configuration-output-properties-show_testing_by_default.md "http://schema.nethserver.org/betterrepo/get-configuration-output.json#/properties/show_testing_by_default")

### show_testing_by_default Type

`boolean`

## auto_pin_on_install



`auto_pin_on_install`

* is required

* Type: `boolean`

* cannot be null

* defined in: [get-configuration output](get-configuration-output-properties-auto_pin_on_install.md "http://schema.nethserver.org/betterrepo/get-configuration-output.json#/properties/auto_pin_on_install")

### auto_pin_on_install Type

`boolean`
