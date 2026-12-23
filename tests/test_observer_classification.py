"""Shared timing cues for the Observer tables and the broadcast."""

from tests.test_observer_server import _run_page_script


def test_a_record_holder_can_lose_time_on_the_next_lap_and_gain_on_the_leader():
    _run_page_script(
        r"""
const assert = require("node:assert/strict");
const race = {live:true, session:{mode:"race", sectors:3}};
const row = {pos:2, best_ms:60000, last_ms:61000, fastest:true,
  best_lap_sectors_ms:[20000,21000,19000], current_sectors:[{ms:19900}],
  gap_change_ms:-100, int_change_ms:200};
assert.match(timingPlace(race,row), /fastest gaining/);
assert.equal(bestClass(row),"fastest");
assert.equal(lapClass(row),"bad");
assert.equal(gapClass(race,row,true),"good");
assert.equal(gapClass(race,row,false),"bad");
assert.equal(gapClass(race,{...row, laps_down:1},true),"");
row.current_sectors.push({ms:21200});
assert.match(timingPlace(race,row), /fastest losing/);
assert.equal(markClass(row.current_sectors[0], row, 0)," pb");
assert.equal(markClass(row.current_sectors[1], row, 1)," bad");
assert.equal(markClass({ms:19900,mark:2}, row, 0)," fastest");
assert.equal(progressClass(race,{...row,pit:true,progress:"pb"}),"");
assert.equal(progressClass({...race,live:false},row),"");
for (const mode of ["qualifying","practice"]) {
  const session = {live:true,session:{mode,sectors:3}};
  assert.equal(gapClass(session,row,true),"");
  assert.ok(timingPlace(session,row).includes(recordLabel(mode)));
}
"""
    )
