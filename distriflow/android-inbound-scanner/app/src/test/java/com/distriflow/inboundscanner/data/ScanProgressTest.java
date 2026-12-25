package com.distriflow.inboundscanner.data;

import org.junit.Test;
import static org.junit.Assert.*;

public class ScanProgressTest {
    @Test public void showsExactServerCountFor100Cartons(){
        assertEquals("0/100",new ScanProgress(0,100).label());
        assertEquals("1/100",new ScanProgress(1,100).label());
        assertEquals("100/100",new ScanProgress(100,100).label());
        assertFalse(new ScanProgress(99,100).complete());assertTrue(new ScanProgress(100,100).complete());
    }
    @Test public void emptyIsNotComplete(){assertFalse(new ScanProgress(0,0).complete());}
    @Test(expected=IllegalArgumentException.class) public void neverOvercounts(){new ScanProgress(101,100);}
    @Test(expected=IllegalArgumentException.class) public void neverNegative(){new ScanProgress(-1,100);}
    @Test public void checksRawCodesNotLinks(){
        assertTrue(ScanProgress.validCode("TH-ABC123"));assertFalse(ScanProgress.validCode("https://example.com/TH-ABC"));
        assertFalse(ScanProgress.validCode(""));assertFalse(ScanProgress.validCode(null));assertFalse(ScanProgress.validCode("A".repeat(81)));
    }
    @Test public void retryIdentityAndBodyAreStable(){
        PendingScan scan=new PendingScan("receipt","TH-ABC","{\"version\":2,\"code\":\"TH-ABC\"}");
        assertEquals(scan.key,scan.key);assertEquals("receipt",scan.documentId);
        assertEquals("{\"version\":2,\"code\":\"TH-ABC\"}",scan.body);
        assertNotEquals(scan.key,new PendingScan(scan.documentId,scan.code,scan.body).key);
    }
}
