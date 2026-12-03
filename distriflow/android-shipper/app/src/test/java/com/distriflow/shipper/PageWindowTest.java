package com.distriflow.shipper;
import com.distriflow.shipper.data.PageWindow;
import org.junit.Test;
import static org.junit.Assert.*;

public class PageWindowTest {
    @Test public void emptyHasOnePage(){assertEquals(1,PageWindow.pages(0,10));assertEquals(0,PageWindow.end(1,0,10));}
    @Test public void lastPartialPage(){assertEquals(3,PageWindow.pages(21,10));assertEquals(20,PageWindow.start(3,21,10));assertEquals(21,PageWindow.end(3,21,10));}
    @Test public void deletionClampsPage(){assertEquals(2,PageWindow.clamp(3,20,10));}
    @Test public void negativePageClamps(){assertEquals(1,PageWindow.clamp(-4,100,10));}
    @Test public void invalidSizeCannotDivideByZero(){assertEquals(5,PageWindow.pages(5,0));}
    @Test public void exactPageBoundary(){assertEquals(2,PageWindow.pages(20,10));assertEquals(20,PageWindow.end(2,20,10));}
}
