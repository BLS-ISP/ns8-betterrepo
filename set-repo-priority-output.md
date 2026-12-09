# set-repo-priority output Schema

```txt
http://schema.nethserver.org/betterrepo/set-repo-priority-output.json
```

Output schema of BetterRepo set-repo-priority action

| Abstract            | Extensible | Status         | Identifiable | Custom Properties | Additional Properties | Access Restrictions | Defined In                                                                                       |
| :------------------ | :--------- | :------------- | :----------- | :---------------- | :-------------------- | :------------------ | :----------------------------------------------------------------------------------------------- |
| Can be instantiated | No         | Unknown status | No           | Forbidden         | Allowed               | none                | [set-repo-priority-output.json](betterrepo/set-repo-priority-output.json "open original schema") |

## set-repo-priority output Type

`object` ([set-repo-priority output](set-repo-priority-output.md))

# set-repo-priority output Properties

| Property                                    | Type      | Required | Nullable       | Defined by                                                                                                                                                                                     |
| :------------------------------------------ | :-------- | :------- | :------------- | :--------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| [name](#name)                               | `string`  | Required | cannot be null | [set-repo-priority output](set-repo-priority-output-properties-name.md "http://schema.nethserver.org/betterrepo/set-repo-priority-output.json#/properties/name")                               |
| [priority](#priority)                       | `integer` | Required | cannot be null | [set-repo-priority output](set-repo-priority-output-properties-priority.md "http://schema.nethserver.org/betterrepo/set-repo-priority-output.json#/properties/priority")                       |
| [default_priority](#default_priority)       | `integer` | Required | cannot be null | [set-repo-priority output](set-repo-priority-output-properties-default_priority.md "http://schema.nethserver.org/betterrepo/set-repo-priority-output.json#/properties/default_priority")       |
| [has_custom_priority](#has_custom_priority) | `boolean` | Required | cannot be null | [set-repo-priority output](set-repo-priority-output-properties-has_custom_priority.md "http://schema.nethserver.org/betterrepo/set-repo-priority-output.json#/properties/has_custom_priority") |

## name



`name`

* is required

* Type: `string`

* cannot be null

* defined in: [set-repo-priority output](set-repo-priority-output-properties-name.md "http://schema.nethserver.org/betterrepo/set-repo-priority-output.json#/properties/name")

### name Type

`string`

## priority



`priority`

* is required

* Type: `integer`

* cannot be null

* defined in: [set-repo-priority output](set-repo-priority-output-properties-priority.md "http://schema.nethserver.org/betterrepo/set-repo-priority-output.json#/properties/priority")

### priority Type

`integer`

### priority Constraints

**maximum**: the value of this number must smaller than or equal to: `1000`

**minimum**: the value of this number must greater than or equal to: `0`

## default_priority



`default_priority`

* is required

* Type: `integer`

* cannot be null

* defined in: [set-repo-priority output](set-repo-priority-output-properties-default_priority.md "http://schema.nethserver.org/betterrepo/set-repo-priority-output.json#/properties/default_priority")

### default_priority Type

`integer`

### default_priority Constraints

**maximum**: the value of this number must smaller than or equal to: `1000`

**minimum**: the value of this number must greater than or equal to: `0`

## has_custom_priority



`has_custom_priority`

* is required

* Type: `boolean`

* cannot be null

* defined in: [set-repo-priority output](set-repo-priority-output-properties-has_custom_priority.md "http://schema.nethserver.org/betterrepo/set-repo-priority-output.json#/properties/has_custom_priority")

### has_custom_priority Type

`boolean`
