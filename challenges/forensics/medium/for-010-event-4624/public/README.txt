WINDOWS SECURITY LOG EXPORT
Host     : DC01.lks.local
Format   : wevtutil-style XML export
Window   : 3 October 2026, 01:00-03:10 UTC

Useful event IDs:
4625 - failed logon
4624 - successful logon (LogonType 10 = RemoteInteractive)
4688 - process creation (SubjectLogonId links to TargetLogonId)
4720 - user account created

An external address produced repeated failures, then a successful
remote interactive logon. A process started under that logon ID.
The process command line used -enc with Base64. Decode it.

Flag format:
LKS{<source-ip>_<account>_<marker>}
The marker is the value after marker= in the decoded script, in
lowercase. Ignore the decoy encoded command that belongs to the
administrator's earlier logon.
