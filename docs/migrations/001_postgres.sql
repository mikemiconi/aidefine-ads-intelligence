-- Deployment template for a dedicated schema. Review with your database administrator.
-- Hosted connection must be bound to the tenant by a trusted server, never a user client.
CREATE TABLE ads_memory (
  tenant text NOT NULL,
  kind text NOT NULL,
  ref text NOT NULL,
  created text NOT NULL,
  expires text NOT NULL,
  payload text NOT NULL,
  PRIMARY KEY (tenant,kind,ref)
);
ALTER TABLE ads_memory ENABLE ROW LEVEL SECURITY;
ALTER TABLE ads_memory FORCE ROW LEVEL SECURITY;
REVOKE ALL ON ads_memory FROM PUBLIC;
CREATE POLICY ads_scope ON ads_memory USING (tenant = current_setting('aidefine.tenant', true))
 WITH CHECK (tenant = current_setting('aidefine.tenant', true));
-- No grants by default. Never use a BYPASSRLS role.
