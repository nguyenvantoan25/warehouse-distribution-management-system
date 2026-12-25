package com.distriflow.inboundscanner.data;

import java.util.UUID;

/** Immutable retry identity; keep exact payload and version after an uncertain POST. */
public final class PendingScan {
    public final String documentId, code, body, key;
    public PendingScan(String documentId, String code, String body) {
        this.documentId = documentId; this.code = code; this.body = body;
        this.key = UUID.randomUUID().toString();
    }
}
