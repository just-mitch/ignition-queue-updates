// SPDX-License-Identifier: UNLICENSED
pragma solidity >=0.8.27;

import {Test} from "forge-std/Test.sol";
import {IPayload} from "l1-contracts/governance/interfaces/IPayload.sol";
import {IValidatorSelection} from "l1-contracts/core/interfaces/IValidatorSelection.sol";
import {GovernanceProposer} from "l1-contracts/governance/proposer/GovernanceProposer.sol";
import {Slot} from "l1-contracts/shared/libraries/TimeMath.sol";
import {RoundAccounting} from "l1-contracts/governance/proposer/EmpireBase.sol";

contract GetStats is Test {
    address immutable governance = 0x1102471Eb3378FEE427121c9EfcEa452E4B6B75e;
    IValidatorSelection immutable rollup = IValidatorSelection(0x603bb2c05D474794ea97805e8De69bCcFb3bCA12);
    IPayload immutable payload = IPayload(0x05d2A884760f801C1C59369f6fe576132e8Ef96C);
    GovernanceProposer immutable governanceProposer = GovernanceProposer(0x06Ef1DcF87E419C48B94a331B252819FADbD63ef);

    function run() public {
        lookAtRounds();
    }

    function lookAtRounds() public {
        uint256 lifetime = governanceProposer.LIFETIME_IN_ROUNDS();
        uint256 n = governanceProposer.QUORUM_SIZE();
        uint256 m = governanceProposer.ROUND_SIZE();

        emit log_named_uint("lifetime", lifetime);
        emit log_named_uint("quorum size", n);
        emit log_named_uint("round size  ", m);

        Slot currentSlot = rollup.getCurrentSlot();
        uint256 currentRound = governanceProposer.computeRound(currentSlot);
        emit log_named_uint("currentSlot     ", Slot.unwrap(currentSlot));
        emit log_named_uint("currentRound    ", currentRound);
        emit log_named_uint("slots into round", 1 + Slot.unwrap(currentSlot) % m);

        uint256 lowerLimit = currentRound > lifetime ? currentRound - lifetime : 0;
        bool found = false;

        for (uint256 i = lowerLimit; i <= currentRound; i++) {
            RoundAccounting memory r = governanceProposer.getRoundData(address(rollup), i);
            uint256 signalCount = governanceProposer.signalCount(address(rollup), i, r.payloadWithMostSignals);

            emit log_named_uint("Proposal at round", i);
            emit log_named_uint("\tsignalCount", signalCount);
            emit log_named_address("\tpayloadWithMostSignals", address(r.payloadWithMostSignals));

            if (!r.executed && signalCount >= n) {
                emit log_named_uint("\tGood proposal at round", i);
                found = true;
            }
        }

        if (!found) {
            emit log("No good proposal found");
        }
    }
}
