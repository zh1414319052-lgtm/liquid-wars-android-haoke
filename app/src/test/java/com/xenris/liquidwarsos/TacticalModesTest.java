// SPDX-License-Identifier: GPL-3.0-or-later
package com.xenris.liquidwarsos;

import org.junit.Test;
import org.junit.runner.RunWith;
import org.robolectric.RobolectricTestRunner;
import org.robolectric.annotation.Config;
import static org.junit.Assert.*;

@RunWith(RobolectricTestRunner.class)
@Config(sdk = 28)
public class TacticalModesTest {
    @Test
    public void flagsAreDistinctAndNonOverlapping() {
        int[] bits = {
                TacticalModes.FLAG_KING,
                TacticalModes.FLAG_TERRAIN_STORM,
                TacticalModes.FLAG_GENE,
                TacticalModes.FLAG_FOG,
                TacticalModes.FLAG_SANDBOX
        };
        int mask = 0;
        for (int b : bits) {
            assertTrue("Flag must be positive power of two", b > 0 && (b & (b - 1)) == 0);
            assertEquals("Flags must not overlap", 0, mask & b);
            mask |= b;
        }
        assertEquals(0x1f, mask);
    }

    @Test
    public void allFiveGenesHaveDistinctLabelsAndColors() {
        for (int g = TacticalModes.GENE_VISCOUS; g <= TacticalModes.GENE_ROUT; g++) {
            assertFalse(TacticalModes.geneName(g).isEmpty());
            assertFalse(TacticalModes.geneTag(g).isEmpty());
            assertFalse(TacticalModes.geneDesc(g).isEmpty());
            assertNotEquals(0, TacticalModes.geneColor(g));
        }
        assertNotEquals(TacticalModes.geneName(TacticalModes.GENE_VISCOUS),
                TacticalModes.geneName(TacticalModes.GENE_MERCURY));
    }

    @Test
    public void defaultsStayWithinAllowedModeScope() {
        assertEquals(
                TacticalModes.FLAG_KING | TacticalModes.FLAG_TERRAIN_STORM | TacticalModes.FLAG_GENE | TacticalModes.FLAG_FOG,
                TacticalModes.DEFAULT_EXPEDITION_FLAGS
        );
        assertEquals(
                TacticalModes.FLAG_KING | TacticalModes.FLAG_GENE,
                TacticalModes.DEFAULT_CLASSIC_FLAGS
        );
        assertEquals(0, TacticalModes.DEFAULT_CLASSIC_FLAGS & TacticalModes.FLAG_FOG);
        assertEquals(0, TacticalModes.DEFAULT_CLASSIC_FLAGS & TacticalModes.FLAG_TERRAIN_STORM);
    }

    @Test
    public void activeSlotsIncludeFourDistinctTargetsAndEvaporateTail() {
        assertEquals(4, ActiveSlots.COUNT);
        assertEquals(3, ActiveSlots.EVAPORATE);
        float w = 960f, h = 440f;
        float start = w - ActiveSlots.WIDTH;
        for (int k = 0; k < ActiveSlots.COUNT; k++) {
            assertEquals(k, ActiveSlots.hit(start + k * 57f + 26f, h - 38f, w, h));
        }
        assertEquals(-1, ActiveSlots.hit(start - 6f, h - 38f, w, h));
        int teams = 2;
        int tail = 11 + teams * ExpeditionSnapshot.STRIDE;
        int[] raw = new int[tail + 9];
        raw[0] = 193;
        raw[1] = 10000;
        raw[4] = teams;
        raw[tail] = BlackHoleVisual.FACTS;
        raw[tail + 7] = 3;
        raw[tail + 8] = 55000;
        ExpeditionSnapshot snap = new ExpeditionSnapshot(raw);
        assertEquals(3, snap.bag(0, ActiveSlots.EVAPORATE));
        assertEquals(45000, snap.cooldown(0, ActiveSlots.EVAPORATE));
    }
}
