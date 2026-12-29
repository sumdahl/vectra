# Sending

The contract between Vectra and the network: a request, a response with timings, and each way a send can fail. Issue: #3.

## Try it

There is nothing to see yet. Run `blood test vectra`: every test passes.

## Checked

- Automated tests, on `Transport.Memory`: a 500 is a response, repeated headers keep their order, answers come back in
  order, every request is recorded, and a send that would take 20 seconds ends when it is cancelled from another thread.

## Known problems

- Nothing goes over the network until #4 adds `Transport.Curl`.
- `Transport.Memory` ignores `timeout` and `max_body`. Prepare `.TimedOut` or `.BodyTooLarge` with `fail_with` instead.

## Where it lives

`vectra/transport.blood` has the contract, and `vectra/transport_memory.blood` the version for tests.
