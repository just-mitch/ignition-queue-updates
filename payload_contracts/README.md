Contains the contract code for the creation of the governance payload at `0x05d2A884760f801C1C59369f6fe576132e8Ef96C`.

Includes the ability to show governance simulating the execution of the payload.

```
forge script FasterIgnitionSim -vvvv --rpc-url your_rpc
```

You can also view the state of sequencer signaling and Governance proposals. Note that proposal 0 will not exist until the sequencers signal support for the payload and submit it to Governance. See [the docs](https://docs.aztec.network/network/operation/sequencer_management/creating_and_voting_on_proposals) for more info.

```
forge script GetStats --sig "lookAtRounds()" -vvv --rpc-url your_rpc
forge script GetStats --sig "lookAtProposal(uint)" 0 -vvv --rpc-url your_rpc
forge script GetStats --sig "lookAtPayload(address)" 0x05d2A884760f801C1C59369f6fe576132e8Ef96C -vvv --rpc-url your_rpc
```
