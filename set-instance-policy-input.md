# set-instance-policy input Schema

```txt
http://schema.nethserver.org/betterrepo/set-instance-policy-input.json
```

Input schema of BetterRepo set-instance-policy action

| Abstract            | Extensible | Status         | Identifiable | Custom Properties | Additional Properties | Access Restrictions | Defined In                                                                                         |
| :------------------ | :--------- | :------------- | :----------- | :---------------- | :-------------------- | :------------------ | :------------------------------------------------------------------------------------------------- |
| Can be instantiated | No         | Unknown status | No           | Forbidden         | Forbidden             | none                | [set-instance-policy-input.json](betterrepo/set-instance-policy-input.json "open original schema") |

## set-instance-policy input Type

`object` ([set-instance-policy input](set-instance-policy-input.md))

# set-instance-policy input Properties

| Property                        | Type     | Required | Nullable       | Defined by                                                                                                                                                                            |
| :------------------------------ | :------- | :------- | :------------- | :------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| [instance](#instance)           | `string` | Required | cannot be null | [set-instance-policy input](set-instance-policy-input-properties-instance.md "http://schema.nethserver.org/betterrepo/set-instance-policy-input.json#/properties/instance")           |
| [repository](#repository)       | `string` | Optional | cannot be null | [set-instance-policy input](set-instance-policy-input-properties-repository.md "http://schema.nethserver.org/betterrepo/set-instance-policy-input.json#/properties/repository")       |
| [version_track](#version_track) | `string` | Optional | cannot be null | [set-instance-policy input](set-instance-policy-input-properties-version_track.md "http://schema.nethserver.org/betterrepo/set-instance-policy-input.json#/properties/version_track") |

## instance

Target module instance ID (e.g. glpi1)

`instance`

* is required

* Type: `string`

* cannot be null

* defined in: [set-instance-policy input](set-instance-policy-input-properties-instance.md "http://schema.nethserver.org/betterrepo/set-instance-policy-input.json#/properties/instance")

### instance Type

`string`

### instance Constraints

**minimum length**: the minimum number of characters for this string is: `2`

**pattern**: the string must match the following regular expression:&#x20;

```regexp
^[a-zA-Z0-9][a-zA-Z0-9_-]*[0-9]+$
```

[try pattern](https://regexr.com/?expression=%5E%5Ba-zA-Z0-9%5D%5Ba-zA-Z0-9_-%5D*%5B0-9%5D%2B%24 "try regular expression with regexr.com")

## repository

Pinned repository name (empty string clears the pin)

`repository`

* is optional

* Type: `string`

* cannot be null

* defined in: [set-instance-policy input](set-instance-policy-input-properties-repository.md "http://schema.nethserver.org/betterrepo/set-instance-policy-input.json#/properties/repository")

### repository Type

`string`

## version_track

Version track policy: '', '<major>.x', '<major>.<minor>.x', or '=<semver>'

`version_track`

* is optional

* Type: `string`

* cannot be null

* defined in: [set-instance-policy input](set-instance-policy-input-properties-version_track.md "http://schema.nethserver.org/betterrepo/set-instance-policy-input.json#/properties/version_track")

### version_track Type

`string`
