# Prokrust control protocol

The control API defines five Connect services for a Prokrust installation.
Each RPC includes a request and a response or error example.

- [Catalog, training and prediction](proto/prokrust/api/v1alpha1/service.proto)
- [Provider catalog](proto/prokrust/api/v1alpha1/providers.proto)
- [Licensing](proto/prokrust/api/v1alpha1/licensing.proto)

The [Buf Schema Registry](https://buf.build/prokrust/control) provides the
published schema and generated clients. The [commit pin](buf.commit) identifies
the exact public schema used here.

## Development

Install Buf 1.76.0 and Python 3.11 or later. Run all checks from the repository root.

```sh
sh scripts/check.sh
```

The checks verify formatting, lint the module, compare the schema and comments
with the pinned Buf commit, and decode the ProtoJSON examples.

## License

[Apache License 2.0](LICENSE)

## Publishing

For schema changes, push the reviewed files to the public Buf module and
update [buf.commit](buf.commit). Tag the merged Git revision with a version
prefixed by `v`. The release workflow compares the sources against the
pinned commit before adding the same label to Buf. Existing labels are
verified and never moved.
