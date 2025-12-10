// SPDX-License-Identifier: UNLICENSED
pragma solidity >=0.8.27;

import {Test} from "forge-std/Test.sol";
import {FasterIgnitionQueuePayload} from "../src/FasterIgnitionQueuePayload.sol";
import {IStakingCore} from "l1-contracts/core/interfaces/IStaking.sol";
import {StakingQueueConfig} from "l1-contracts/core/libraries/compressed-data/StakingQueueConfig.sol";

contract FasterIgnitionQueuePayloadTest is Test {
    FasterIgnitionQueuePayload public fasterIgnitionQueuePayload;

    function setUp() public {
        fasterIgnitionQueuePayload = new FasterIgnitionQueuePayload();
    }

    function test_GetActions() public {
        fasterIgnitionQueuePayload.getActions();
        assertEq(fasterIgnitionQueuePayload.getActions().length, 1);
        assertEq(fasterIgnitionQueuePayload.getActions()[0].target, 0x603bb2c05D474794ea97805e8De69bCcFb3bCA12);
        assertEq(
            fasterIgnitionQueuePayload.getActions()[0].data,
            abi.encodeWithSelector(
                IStakingCore.updateStakingQueueConfig.selector,
                StakingQueueConfig({
                    bootstrapValidatorSetSize: 500,
                    bootstrapFlushSize: 500,
                    normalFlushSizeMin: 1,
                    normalFlushSizeQuotient: 400,
                    maxQueueFlushSize: 4
                })
            )
        );
        assertEq(fasterIgnitionQueuePayload.getURI(), "https://github.com/just-mitch/ignition-queue-updates");
    }
}
