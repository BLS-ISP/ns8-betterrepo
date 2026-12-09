# priority Schema

```txt
http://schema.nethserver.org/betterrepo/set-repo-priority-input.json#/properties/priority
```

Numeric repository priority (0-1000, higher wins; null resets to default)

| Abstract            | Extensible | Status         | Identifiable            | Custom Properties | Additional Properties | Access Restrictions | Defined In                                                                                       |
| :------------------ | :--------- | :------------- | :---------------------- | :---------------- | :-------------------- | :------------------ | :----------------------------------------------------------------------------------------------- |
| Can be instantiated | No         | Unknown status | Unknown identifiability | Forbidden         | Allowed               | none                | [set-repo-priority-input.json\*](betterrepo/set-repo-priority-input.json "open original schema") |

## priority Type

`integer`

## priority Constraints

**maximum**: the value of this number must smaller than or equal to: `1000`

**minimum**: the value of this number must greater than or equal to: `0`
