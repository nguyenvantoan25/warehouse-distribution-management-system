package com.distriflow.shipper;
import com.distriflow.shipper.data.TaskRules;
import org.junit.Test;
import java.util.List;
import java.util.Set;
import static org.junit.Assert.*;

public class TaskRulesTest {
    @Test public void warehouseIssueIsNotCompleted(){assertTrue(TaskRules.deliveryInProgress("handed_over"));assertTrue(TaskRules.deliveryInProgress("destination_arrived"));assertTrue(TaskRules.deliveryInProgress("delivered"));assertFalse(TaskRules.deliveryInProgress("completed"));}
    @Test public void onlyRetailerReceiptCompletes(){assertEquals("Đã giao · Chờ đại lý xác nhận",TaskRules.statusLabel("delivered",true,true));assertEquals("Hoàn thành",TaskRules.statusLabel("completed",true,true));}
    @Test public void deliveryCannotRescanStock(){for(String status:List.of("destination_arrived","delivered","completed"))assertFalse(TaskRules.canScan(status,true,true));}
    @Test public void needsArrival(){assertFalse(TaskRules.canScan("ready_for_handover",true,false));}
    @Test public void needsAcceptance(){assertFalse(TaskRules.canScan("ready_for_handover",false,true));}
    @Test public void allPackagesMustMatch(){assertTrue(TaskRules.canConfirm("ready_for_handover",true,true,List.of("P1","P2"),Set.of("P1","P2")));}
    @Test public void sameCountWrongCodeDoesNotPass(){assertFalse(TaskRules.canConfirm("ready_for_handover",true,true,List.of("P1","P2"),Set.of("P1","WRONG")));}
    @Test public void emptyPackagesNeverConfirm(){assertFalse(TaskRules.canConfirm("ready_for_handover",true,true,List.of(),Set.of()));}
    @Test public void completedCannotScan(){assertFalse(TaskRules.canScan("handed_over",true,true));}
    @Test public void pendingCannotScan(){assertFalse(TaskRules.canScan("pending_confirmations",true,true));}
    @Test public void unknownStatusIsNeverReady(){assertFalse(TaskRules.canScan("cancelled",true,true));assertTrue(TaskRules.statusLabel("cancelled",true,true).contains("chưa hỗ trợ"));}
    @Test public void acceptanceIsNotPhysicalReceipt(){assertEquals("Đã nhận nhiệm vụ",TaskRules.statusLabel("ready_for_handover",true,false));}
    @Test public void noAcceptanceIsWaiting(){assertEquals("Chờ nhận nhiệm vụ",TaskRules.statusLabel("ready_for_handover",false,false));}
    @Test public void pendingDoesNotClaimCompleted(){assertEquals("Chờ kho xác nhận",TaskRules.statusLabel("pending_confirmations",true,true));}
    @Test public void wrongAndDuplicateCodesDoNotPass(){assertFalse(TaskRules.scanIssue("X",List.of("P1","P2"),Set.of()).isEmpty());assertFalse(TaskRules.scanIssue("P1",List.of("P1","P2"),Set.of("P1")).isEmpty());}
    @Test public void matchingCodeIsOnlyCandidateForServerCheck(){assertEquals("",TaskRules.scanIssue(" P2 ",List.of("P1","P2"),Set.of("P1")));}
    @Test public void blankAndOversizedCodesAreRejected(){assertFalse(TaskRules.scanIssue(" ",List.of(),Set.of()).isEmpty());assertFalse(TaskRules.scanIssue("x".repeat(81),List.of(),Set.of()).isEmpty());}
}
