// SPDX-License-Identifier: UNLICENSED
pragma solidity >=0.8.27;

import {IStakingCore} from "l1-contracts/core/interfaces/IStaking.sol";
import {StakingQueueConfig} from "l1-contracts/core/libraries/compressed-data/StakingQueueConfig.sol";
import {IPayload} from "l1-contracts/governance/interfaces/IPayload.sol";

contract FasterIgnitionQueuePayload is IPayload {
    IStakingCore public immutable STAKING;
    StakingQueueConfig public stakingQueueConfig;

    constructor() {
        STAKING = IStakingCore(0x603bb2c05D474794ea97805e8De69bCcFb3bCA12);
        stakingQueueConfig = StakingQueueConfig({
            bootstrapValidatorSetSize: 500,
            bootstrapFlushSize: 500,
            normalFlushSizeMin: 1,
            normalFlushSizeQuotient: 400,
            maxQueueFlushSize: 4
        });
    }

    function getActions() external view override(IPayload) returns (IPayload.Action[] memory) {
        IPayload.Action[] memory res = new IPayload.Action[](1);

        res[0] = Action({
            target: address(STAKING),
            data: abi.encodeWithSelector(IStakingCore.updateStakingQueueConfig.selector, stakingQueueConfig)
        });

        return res;
    }

    function getURI() external pure override(IPayload) returns (string memory) {
        return "https://github.com/just-mitch/ignition-queue-updates";
    }
}
