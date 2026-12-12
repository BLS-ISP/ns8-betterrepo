# set-instance-policy output Schema

```txt
http://schema.nethserver.org/betterrepo/set-instance-policy-output.json
```

Output schema of BetterRepo set-instance-policy action

| Abstract            | Extensible | Status         | Identifiable | Custom Properties | Additional Properties | Access Restrictions | Defined In                                                                                           |
| :------------------ | :--------- | :------------- | :----------- | :---------------- | :-------------------- | :------------------ | :--------------------------------------------------------------------------------------------------- |
| Can be instantiated | No         | Unknown status | No           | Forbidden         | Allowed               | none                | [set-instance-policy-output.json](betterrepo/set-instance-policy-output.json "open original schema") |

## set-instance-policy output Type

`object` ([set-instance-policy output](set-instance-policy-output.md))

# set-instance-policy output Properties

| Property                        | Type     | Required | Nullable       | Defined by                                                                                                                                                                               |
| :------------------------------ | :------- | :------- | :------------- | :--------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| [instance](#instance)           | `string` | Required | cannot be null | [set-instance-policy output](set-instance-policy-output-properties-instance.md "http://schema.nethserver.org/betterrepo/set-instance-policy-output.json#/properties/instance")           |
| [repository](#repository)       | `string` | Required | cannot be null | [set-instance-policy output](set-instance-policy-output-properties-repository.md "http://schema.nethserver.org/betterrepo/set-instance-policy-output.json#/properties/repository")       |
| [version_track](#version_track) | `string` | Required | cannot be null | [set-instance-policy output](set-instance-policy-output-properties-version_track.md "http://schema.nethserver.org/betterrepo/set-instance-policy-output.json#/properties/version_track") |

## instance



`instance`

* is required

* Type: `string`

* cannot be null

* defined in: [set-instance-policy output](set-instance-policy-output-properties-instance.md "http://schema.nethserver.org/betterrepo/set-instance-policy-output.json#/properties/instance")

### instance Type

`string`

## repository



`repository`

* is required

* Type: `string`

* cannot be null

* defined in: [set-instance-policy output](set-instance-policy-output-properties-repository.md "http://schema.nethserver.org/betterrepo/set-instance-policy-output.json#/properties/repository")

### repository Type

`string`

## version_track



`version_track`

* is required

* Type: `string`

* cannot be null

* defined in: [set-instance-policy output](set-instance-policy-output-properties-version_track.md "http://schema.nethserver.org/betterrepo/set-instance-policy-output.json#/properties/version_track")

### version_track Type

`string`
