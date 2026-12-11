using System.Text.Json;
using Luz;

// Nexus "Problem whenever applying profile": Unofficial Patch keeps other journals under its
// Recovery folder (ManagerRevision/<id>/journal.json). They are not save-recovery generations and
// must not stop the Apply inspection. Unknown generation schemas warn; damaged schema-one
// generations still fail closed.
internal static class RecoveryJournalScopeChecks
{
    internal static void Run(string root, Action<bool, string> check, Action<Action, string> reject)
    {
        string game = Path.Combine(root, "JournalScopeGame"), recovery = Path.Combine(root, "JournalScopeConfig/NivalisUnofficialPatch/Recovery");
        Directory.CreateDirectory(game); File.WriteAllText(Path.Combine(game, "Nivalis Nights.exe"), "fixture"); File.WriteAllText(Path.Combine(game, "GameAssembly.dll"), "fixture");
        string Journal(string relative, object value)
        {
            string path = Path.Combine(recovery, relative, "journal.json"); Directory.CreateDirectory(Path.GetDirectoryName(path)!);
            File.WriteAllText(path, JsonSerializer.Serialize(value)); return path;
        }
        CompatibilityReport Inspect(params (string Key, string Path)[] files)
        {
            var selected = new SortedDictionary<string, string>(StringComparer.OrdinalIgnoreCase);
            foreach (var (key, path) in files) selected["config/NivalisUnofficialPatch/Recovery/" + key + "/journal.json"] = path;
            return Compatibility.InspectSnapshot(new(game, "fixture", false, selected));
        }
        string managerId = Guid.NewGuid().ToString("N");
        string manager = Journal("ManagerRevision/" + managerId, new { Schema = 1, Id = managerId, SourceSlot = "Slot A", TargetSlot = "Slot A Recovered", State = "Complete", SourceHashes = new Dictionary<string, string> { ["native"] = new string('A', 64) }, FirstFailure = "", FailureOccurrences = 0, OutputNativeHash = new string('B', 64), OutputCompanionHash = new string('C', 64) });
        CompatibilityReport? report = null;
        try { report = Inspect(("ManagerRevision/" + managerId, manager)); } catch (InvalidDataException error) { check(false, "manager-revision journal is not read as a save-recovery generation (" + error.Message + ")"); }
        if (report != null)
        {
            check(report.Status == CompatibilityStatus.CheckedContractsPassed && report.Findings.Count == 0, "manager-revision journal is not read as a save-recovery generation");
            Compatibility.Authorize(report, null); check(true, "profile with a manager-revision journal can be applied without an override");
        }

        string newerId = Guid.NewGuid().ToString("N");
        string newer = Journal(newerId, new { Schema = 2, Id = newerId, State = "Publishing", FutureField = true });
        report = Inspect((newerId, newer));
        check(report.Status == CompatibilityStatus.CheckedContractsPassed && report.Findings.SingleOrDefault() is { Code: "RecoveryGenerationSkipped", Severity: "Warning", CanOverride: true }, "newer recovery generation schema is reported as a warning");
        Compatibility.Authorize(report, null); check(true, "newer recovery generation schema does not block Apply");

        string damagedId = Guid.NewGuid().ToString("N");
        string damaged = Journal(damagedId, new { Schema = 1, Id = damagedId, SourceSlot = "Slot B", TargetSlot = "Recovered Slot B", NativeHash = "not-a-hash", State = "Publishing" });
        report = Inspect((damagedId, damaged));
        check(report.Status == CompatibilityStatus.Incompatible && report.Findings.Any(f => f is { Code: "InvalidSaveRecovery", Severity: "Error", CanOverride: false }), "damaged schema-one generation is reported as a non-overrideable error");
        reject(() => Compatibility.Acknowledge(report), "damaged schema-one generation cannot be overridden");

        string scanRoot = Path.Combine(root, "JournalScopeScan/NivalisUnofficialPatch/Recovery"), scanSaves = Path.Combine(root, "JournalScopeScanSaves");
        Directory.CreateDirectory(scanSaves);
        string ScanJournal(string relative, object value)
        {
            string path = Path.Combine(scanRoot, relative, "journal.json"); Directory.CreateDirectory(Path.GetDirectoryName(path)!);
            File.WriteAllText(path, JsonSerializer.Serialize(value)); return path;
        }
        ScanJournal("ManagerRevision/" + managerId, new { Schema = 1, Id = managerId });
        ScanJournal(newerId, new { Schema = 2, Id = newerId, State = "Publishing" });
        var scan = SaveRecoveryJournals.Interrupted(scanSaves, Path.Combine(root, "JournalScopeScan"), scanRoot);
        check(scan.Interrupted.Length == 0 && scan.Skipped.SequenceEqual(new[] { newerId }), "Maintenance recovery scan skips newer-schema generations and ignores manager-revision records");
        ScanJournal(damagedId, new { Schema = 1, Id = damagedId, SourceSlot = "Slot B", TargetSlot = "Recovered Slot B", NativeHash = "not-a-hash", State = "Publishing" });
        reject(() => SaveRecoveryJournals.Interrupted(scanSaves, Path.Combine(root, "JournalScopeScan"), scanRoot), "Maintenance recovery scan still refuses a damaged schema-one generation");

        string unreadableId = Guid.NewGuid().ToString("N");
        string unreadable = Path.Combine(recovery, unreadableId, "journal.json"); Directory.CreateDirectory(Path.GetDirectoryName(unreadable)!); File.WriteAllText(unreadable, "{\"Schema\":1,");
        report = Inspect((unreadableId, unreadable));
        check(report.Status == CompatibilityStatus.Incompatible && report.Findings.Any(f => f is { Code: "InvalidSaveRecovery", CanOverride: false }), "truncated generation journal fails closed with a report instead of a worker crash");
    }
}
