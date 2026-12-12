# set-repo-priority input Schema

```txt
http://schema.nethserver.org/betterrepo/set-repo-priority-input.json
```

Input schema of BetterRepo set-repo-priority action

| Abstract            | Extensible | Status         | Identifiable | Custom Properties | Additional Properties | Access Restrictions | Defined In                                                                                     |
| :------------------ | :--------- | :------------- | :----------- | :---------------- | :-------------------- | :------------------ | :--------------------------------------------------------------------------------------------- |
| Can be instantiated | No         | Unknown status | No           | Forbidden         | Forbidden             | none                | [set-repo-priority-input.json](betterrepo/set-repo-priority-input.json "open original schema") |

## set-repo-priority input Type

`object` ([set-repo-priority input](set-repo-priority-input.md))

# set-repo-priority input Properties

| Property              | Type      | Required | Nullable       | Defined by                                                                                                                                                            |
| :-------------------- | :-------- | :------- | :------------- | :-------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| [name](#name)         | `string`  | Required | cannot be null | [set-repo-priority input](set-repo-priority-input-properties-name.md "http://schema.nethserver.org/betterrepo/set-repo-priority-input.json#/properties/name")         |
| [priority](#priority) | `integer` | Optional | can be null    | [set-repo-priority input](set-repo-priority-input-properties-priority.md "http://schema.nethserver.org/betterrepo/set-repo-priority-input.json#/properties/priority") |

## name

Cluster repository name

`name`

* is required

* Type: `string`

* cannot be null

* defined in: [set-repo-priority input](set-repo-priority-input-properties-name.md "http://schema.nethserver.org/betterrepo/set-repo-priority-input.json#/properties/name")

### name Type

`string`

### name Constraints

**minimum length**: the minimum number of characters for this string is: `1`

## priority

Numeric repository priority (0-1000, higher wins; null resets to default)

`priority`

* is optional

* Type: `integer`

* can be null

* defined in: [set-repo-priority input](set-repo-priority-input-properties-priority.md "http://schema.nethserver.org/betterrepo/set-repo-priority-input.json#/properties/priority")

### priority Type

`integer`

### priority Constraints

**maximum**: the value of this number must smaller than or equal to: `1000`

**minimum**: the value of this number must greater than or equal to: `0`
