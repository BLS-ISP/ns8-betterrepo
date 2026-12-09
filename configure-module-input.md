# configure-module input Schema

```txt
http://schema.nethserver.org/betterrepo/configure-module-input.json
```

Input schema of BetterRepo configure-module action

| Abstract            | Extensible | Status         | Identifiable | Custom Properties | Additional Properties | Access Restrictions | Defined In                                                                                   |
| :------------------ | :--------- | :------------- | :----------- | :---------------- | :-------------------- | :------------------ | :------------------------------------------------------------------------------------------- |
| Can be instantiated | No         | Unknown status | No           | Forbidden         | Forbidden             | none                | [configure-module-input.json](betterrepo/configure-module-input.json "open original schema") |

## configure-module input Type

`object` ([configure-module input](configure-module-input.md))

# configure-module input Properties

| Property                                            | Type      | Required | Nullable       | Defined by                                                                                                                                                                                       |
| :-------------------------------------------------- | :-------- | :------- | :------------- | :----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| [catalog_enabled](#catalog_enabled)                 | `boolean` | Optional | cannot be null | [configure-module input](configure-module-input-properties-catalog_enabled.md "http://schema.nethserver.org/betterrepo/configure-module-input.json#/properties/catalog_enabled")                 |
| [catalog_url](#catalog_url)                         | `string`  | Optional | cannot be null | [configure-module input](configure-module-input-properties-catalog_url.md "http://schema.nethserver.org/betterrepo/configure-module-input.json#/properties/catalog_url")                         |
| [show_testing_by_default](#show_testing_by_default) | `boolean` | Optional | cannot be null | [configure-module input](configure-module-input-properties-show_testing_by_default.md "http://schema.nethserver.org/betterrepo/configure-module-input.json#/properties/show_testing_by_default") |
| [auto_pin_on_install](#auto_pin_on_install)         | `boolean` | Optional | cannot be null | [configure-module input](configure-module-input-properties-auto_pin_on_install.md "http://schema.nethserver.org/betterrepo/configure-module-input.json#/properties/auto_pin_on_install")         |

## catalog_enabled

Enable or disable remote community app catalog discovery

`catalog_enabled`

* is optional

* Type: `boolean`

* cannot be null

* defined in: [configure-module input](configure-module-input-properties-catalog_enabled.md "http://schema.nethserver.org/betterrepo/configure-module-input.json#/properties/catalog_enabled")

### catalog_enabled Type

`boolean`

## catalog_url

HTTPS URL of catalog.json (empty string resets to default)

`catalog_url`

* is optional

* Type: `string`

* cannot be null

* defined in: [configure-module input](configure-module-input-properties-catalog_url.md "http://schema.nethserver.org/betterrepo/configure-module-input.json#/properties/catalog_url")

### catalog_url Type

`string`

## show_testing_by_default

Show testing-only apps by default in Discover

`show_testing_by_default`

* is optional

* Type: `boolean`

* cannot be null

* defined in: [configure-module input](configure-module-input-properties-show_testing_by_default.md "http://schema.nethserver.org/betterrepo/configure-module-input.json#/properties/show_testing_by_default")

### show_testing_by_default Type

`boolean`

## auto_pin_on_install

Automatically pin newly installed instances to their source repository

`auto_pin_on_install`

* is optional

* Type: `boolean`

* cannot be null

* defined in: [configure-module input](configure-module-input-properties-auto_pin_on_install.md "http://schema.nethserver.org/betterrepo/configure-module-input.json#/properties/auto_pin_on_install")

### auto_pin_on_install Type

`boolean`
