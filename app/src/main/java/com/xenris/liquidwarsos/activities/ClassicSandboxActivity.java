// SPDX-License-Identifier: GPL-3.0-or-later
package com.xenris.liquidwarsos.activities;

import com.xenris.liquidwarsos.AiDifficulty;
import com.xenris.liquidwarsos.AllianceRules;
import com.xenris.liquidwarsos.ClassicPair;
import com.xenris.liquidwarsos.NativeInterface;
import com.xenris.liquidwarsos.StaticBits;

/** The simulation owns a single native state per process. Keep the suspended
 * match intact while trying items. Subsequent trials reuse this same sandbox. */
public final class ClassicSandboxActivity extends GameActivity {
    public static final String ARENA="sandbox_arena";
    void prepareSandbox(){
        StaticBits.init();
        int id=getIntent().getIntExtra(ARENA,1);
        if(!ClassicPair.includes(id))id=1;
        StaticBits.map=id;
        StaticBits.dotsPerTeam=350;
        StaticBits.timeLimit=10*60;
        StaticBits.operationsMode=0;
        StaticBits.aiDifficulty=AiDifficulty.RELAXED;
        StaticBits.alliances=AllianceRules.solo();
        if(ClassicPair.includes(id))StaticBits.seed=NativeInterface.classicSeed(StaticBits.seed,id,ClassicPair.orientation(this,id));
    }
}
