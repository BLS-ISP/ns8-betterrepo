# get-overview output Schema

```txt
http://schema.nethserver.org/betterrepo/get-overview-output.json
```

Output schema of BetterRepo get-overview action

| Abstract            | Extensible | Status         | Identifiable | Custom Properties | Additional Properties | Access Restrictions | Defined In                                                                             |
| :------------------ | :--------- | :------------- | :----------- | :---------------- | :-------------------- | :------------------ | :------------------------------------------------------------------------------------- |
| Can be instantiated | No         | Unknown status | No           | Forbidden         | Allowed               | none                | [get-overview-output.json](betterrepo/get-overview-output.json "open original schema") |

## get-overview output Type

`object` ([get-overview output](get-overview-output.md))

# get-overview output Properties

| Property                                          | Type      | Required | Nullable       | Defined by                                                                                                                                                                            |
| :------------------------------------------------ | :-------- | :------- | :------------- | :------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| [config](#config)                                 | `object`  | Required | cannot be null | [get-overview output](get-overview-output-properties-config.md "http://schema.nethserver.org/betterrepo/get-overview-output.json#/properties/config")                                 |
| [subscription_is_active](#subscription_is_active) | `boolean` | Required | cannot be null | [get-overview output](get-overview-output-properties-subscription_is_active.md "http://schema.nethserver.org/betterrepo/get-overview-output.json#/properties/subscription_is_active") |
| [leader_core_version](#leader_core_version)       | `string`  | Required | cannot be null | [get-overview output](get-overview-output-properties-leader_core_version.md "http://schema.nethserver.org/betterrepo/get-overview-output.json#/properties/leader_core_version")       |
| [nodes](#nodes)                                   | `array`   | Required | cannot be null | [get-overview output](get-overview-output-properties-nodes.md "http://schema.nethserver.org/betterrepo/get-overview-output.json#/properties/nodes")                                   |
| [repositories](#repositories)                     | `array`   | Required | cannot be null | [get-overview output](get-overview-output-properties-repositories.md "http://schema.nethserver.org/betterrepo/get-overview-output.json#/properties/repositories")                     |
| [available_modules](#available_modules)           | `array`   | Required | cannot be null | [get-overview output](get-overview-output-properties-available_modules.md "http://schema.nethserver.org/betterrepo/get-overview-output.json#/properties/available_modules")           |
| [installed_apps](#installed_apps)                 | `array`   | Required | cannot be null | [get-overview output](get-overview-output-properties-installed_apps.md "http://schema.nethserver.org/betterrepo/get-overview-output.json#/properties/installed_apps")                 |
| [cve](#cve)                                       | `object`  | Optional | cannot be null | [get-overview output](get-overview-output-properties-cve.md "http://schema.nethserver.org/betterrepo/get-overview-output.json#/properties/cve")                                       |
| [catalog](#catalog)                               | `object`  | Optional | cannot be null | [get-overview output](get-overview-output-properties-catalog.md "http://schema.nethserver.org/betterrepo/get-overview-output.json#/properties/catalog")                               |

## config



`config`

* is required

* Type: `object` ([Details](get-overview-output-properties-config.md))

* cannot be null

* defined in: [get-overview output](get-overview-output-properties-config.md "http://schema.nethserver.org/betterrepo/get-overview-output.json#/properties/config")

### config Type

`object` ([Details](get-overview-output-properties-config.md))

## subscription_is_active



`subscription_is_active`

* is required

* Type: `boolean`

* cannot be null

* defined in: [get-overview output](get-overview-output-properties-subscription_is_active.md "http://schema.nethserver.org/betterrepo/get-overview-output.json#/properties/subscription_is_active")

### subscription_is_active Type

`boolean`

## leader_core_version



`leader_core_version`

* is required

* Type: `string`

* cannot be null

* defined in: [get-overview output](get-overview-output-properties-leader_core_version.md "http://schema.nethserver.org/betterrepo/get-overview-output.json#/properties/leader_core_version")

### leader_core_version Type

`string`

## nodes



`nodes`

* is required

* Type: `array`

* cannot be null

* defined in: [get-overview output](get-overview-output-properties-nodes.md "http://schema.nethserver.org/betterrepo/get-overview-output.json#/properties/nodes")

### nodes Type

`array`

## repositories



`repositories`

* is required

* Type: `array`

* cannot be null

* defined in: [get-overview output](get-overview-output-properties-repositories.md "http://schema.nethserver.org/betterrepo/get-overview-output.json#/properties/repositories")

### repositories Type

`array`

## available_modules



`available_modules`

* is required

* Type: `array`

* cannot be null

* defined in: [get-overview output](get-overview-output-properties-available_modules.md "http://schema.nethserver.org/betterrepo/get-overview-output.json#/properties/available_modules")

### available_modules Type

`array`

## installed_apps



`installed_apps`

* is required

* Type: `array`

* cannot be null

* defined in: [get-overview output](get-overview-output-properties-installed_apps.md "http://schema.nethserver.org/betterrepo/get-overview-output.json#/properties/installed_apps")

### installed_apps Type

`array`

## cve



`cve`

* is optional

* Type: `object` ([Details](get-overview-output-properties-cve.md))

* cannot be null

* defined in: [get-overview output](get-overview-output-properties-cve.md "http://schema.nethserver.org/betterrepo/get-overview-output.json#/properties/cve")

### cve Type

`object` ([Details](get-overview-output-properties-cve.md))

## catalog



`catalog`

* is optional

* Type: `object` ([Details](get-overview-output-properties-catalog.md))

* cannot be null

* defined in: [get-overview output](get-overview-output-properties-catalog.md "http://schema.nethserver.org/betterrepo/get-overview-output.json#/properties/catalog")

### catalog Type

`object` ([Details](get-overview-output-properties-catalog.md))
