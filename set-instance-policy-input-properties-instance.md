# instance Schema

```txt
http://schema.nethserver.org/betterrepo/set-instance-policy-input.json#/properties/instance
```

Target module instance ID (e.g. glpi1)

| Abstract            | Extensible | Status         | Identifiable            | Custom Properties | Additional Properties | Access Restrictions | Defined In                                                                                           |
| :------------------ | :--------- | :------------- | :---------------------- | :---------------- | :-------------------- | :------------------ | :--------------------------------------------------------------------------------------------------- |
| Can be instantiated | No         | Unknown status | Unknown identifiability | Forbidden         | Allowed               | none                | [set-instance-policy-input.json\*](betterrepo/set-instance-policy-input.json "open original schema") |

## instance Type

`string`

## instance Constraints

**minimum length**: the minimum number of characters for this string is: `2`

**pattern**: the string must match the following regular expression:&#x20;

```regexp
^[a-zA-Z0-9][a-zA-Z0-9_-]*[0-9]+$
```

[try pattern](https://regexr.com/?expression=%5E%5Ba-zA-Z0-9%5D%5Ba-zA-Z0-9_-%5D*%5B0-9%5D%2B%24 "try regular expression with regexr.com")
