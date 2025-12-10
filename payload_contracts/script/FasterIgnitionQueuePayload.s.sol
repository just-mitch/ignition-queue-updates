// SPDX-License-Identifier: UNLICENSED
pragma solidity >=0.8.27;

import {console} from "forge-std/console.sol";
import {Script} from "forge-std/Script.sol";
import {Vm} from "forge-std/Vm.sol";
import {IPayload} from "l1-contracts/governance/interfaces/IPayload.sol";
import {IStaking} from "l1-contracts/core/interfaces/IStaking.sol";

contract FasterIgnitionSim is Script {
    function run() public {
        address governance = 0x1102471Eb3378FEE427121c9EfcEa452E4B6B75e;
        IStaking rollup = IStaking(0x603bb2c05D474794ea97805e8De69bCcFb3bCA12);
        IPayload payload = IPayload(0x05d2A884760f801C1C59369f6fe576132e8Ef96C);
        IPayload.Action[] memory actions = payload.getActions();

        for (uint256 i = 0; i < actions.length; i++) {
            console.log("\n=== Action", i, "===");
            console.log("Target:", actions[i].target);

            vm.startStateDiffRecording();

            vm.prank(governance);
            (bool success,) = actions[i].target.call(actions[i].data);
            require(success, "Call failed");

            Vm.AccountAccess[] memory accesses = vm.stopAndReturnStateDiff();

            _logStorageWrites(accesses);
        }

        uint256 entryQueueLength = rollup.getEntryQueueLength();
        uint256 entryQueueFlushSize = rollup.getEntryQueueFlushSize();

        console.log("\n=== Results ===");
        console.log("Entry queue length", entryQueueLength);
        console.log("Entry queue flush size", entryQueueFlushSize);
    }

    function _logStorageWrites(Vm.AccountAccess[] memory accesses) internal pure {
        for (uint256 i = 0; i < accesses.length; i++) {
            Vm.AccountAccess memory access = accesses[i];
            uint256 writeCount = 0;

            // Count writes for this account access
            for (uint256 j = 0; j < access.storageAccesses.length; j++) {
                if (access.storageAccesses[j].isWrite && !access.storageAccesses[j].reverted) {
                    writeCount++;
                }
            }

            if (writeCount > 0) {
                console.log("  Contract:", access.account);
                console.log("  Writes:", writeCount);
            }
        }
    }
}
