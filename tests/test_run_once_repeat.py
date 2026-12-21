"""Tests for run-once repeat count, repeat interval, and annotation."""

from unittest.mock import AsyncMock

import pytest
import voluptuous as vol

from tests.test_new_params import (
    MockController,
    MockCoordinator,
    make_controller_entity,
)


class RepeatMockController(MockController):
    """Mock controller that also records direct API requests."""

    def __init__(self, num_stations=3):
        super().__init__(num_stations)
        self.request = AsyncMock(return_value={"result": 1})


class TestRunOnceRepeat:
    @pytest.mark.asyncio
    async def test_no_extras_uses_library_call(self):
        controller = RepeatMockController()
        entity = make_controller_entity(controller, MockCoordinator())
        await entity.run_once(run_seconds=[60, 0, 30])
        controller.run_once_program.assert_called_once_with([60, 0, 30])
        controller.request.assert_not_called()

    @pytest.mark.asyncio
    async def test_repeat_sends_cnt_and_int(self):
        controller = RepeatMockController()
        entity = make_controller_entity(controller, MockCoordinator())
        await entity.run_once(
            run_seconds=[60, 0, 30], repeat_count=3, repeat_interval=15
        )
        controller.run_once_program.assert_not_called()
        controller.request.assert_called_once_with(
            "/cr", {"cnt": 3, "int": 15}, "t=[60,0,30]"
        )

    @pytest.mark.asyncio
    async def test_repeat_with_annotation_uwt_and_qo(self):
        controller = RepeatMockController()
        entity = make_controller_entity(controller, MockCoordinator())
        await entity.run_once(
            run_seconds=[60, 0, 30],
            use_weather_adjustment=True,
            queue_option="append",
            repeat_count=2,
            repeat_interval=30,
            annotation="N",
        )
        controller.request.assert_called_once_with(
            "/cr",
            {"uwt": 1, "qo": 0, "cnt": 2, "int": 30, "anno": ">N"},
            "t=[60,0,30]",
        )

    @pytest.mark.asyncio
    async def test_annotation_keeps_existing_prefix(self):
        controller = RepeatMockController()
        entity = make_controller_entity(controller, MockCoordinator())
        await entity.run_once(
            run_seconds=[60], repeat_count=1, repeat_interval=5, annotation=">W"
        )
        args = controller.request.call_args.args
        assert args[1]["anno"] == ">W"

    @pytest.mark.asyncio
    async def test_zero_repeats_falls_back_to_library_call(self):
        controller = RepeatMockController()
        entity = make_controller_entity(controller, MockCoordinator())
        await entity.run_once(
            run_seconds=[60, 0, 30], repeat_count=0, repeat_interval=0
        )
        controller.run_once_program.assert_called_once_with([60, 0, 30])
        controller.request.assert_not_called()

    @pytest.mark.asyncio
    async def test_repeat_with_index_pairs(self):
        controller = RepeatMockController()
        entity = make_controller_entity(controller, MockCoordinator())
        await entity.run_once(run_seconds={"1": 45}, repeat_count=4, repeat_interval=60)
        controller.request.assert_called_once_with(
            "/cr", {"cnt": 4, "int": 60}, "t=[0,45,0]"
        )

    @pytest.mark.asyncio
    @pytest.mark.parametrize("count,interval", [(3, 0), (0, 15)])
    async def test_mismatched_count_and_interval_rejected(self, count, interval):
        controller = RepeatMockController()
        entity = make_controller_entity(controller, MockCoordinator())
        with pytest.raises(ValueError):
            await entity.run_once(
                run_seconds=[60], repeat_count=count, repeat_interval=interval
            )
        controller.run_once_program.assert_not_called()
        controller.request.assert_not_called()


class TestRunOnceSchema:
    def _schema(self):
        from opensprinkler.const import SCHEMA_SERVICE_RUN_ONCE

        return vol.Schema(SCHEMA_SERVICE_RUN_ONCE)

    def test_existing_call_still_valid(self):
        self._schema()({"run_seconds": [60, 0, 30]})

    def test_repeat_fields_accepted(self):
        data = self._schema()(
            {
                "run_seconds": [60],
                "repeat_count": "3",
                "repeat_interval": 15,
                "annotation": "N",
            }
        )
        assert data["repeat_count"] == 3
        assert data["repeat_interval"] == 15

    def test_count_without_interval_rejected(self):
        with pytest.raises(vol.Invalid):
            self._schema()({"run_seconds": [60], "repeat_count": 3})

    def test_negative_count_rejected(self):
        with pytest.raises(vol.Invalid):
            self._schema()(
                {"run_seconds": [60], "repeat_count": -1, "repeat_interval": 5}
            )
