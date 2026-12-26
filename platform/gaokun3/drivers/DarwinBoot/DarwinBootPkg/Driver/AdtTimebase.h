// SPDX-License-Identifier: BSD-2-Clause-Patent
#ifndef DARWINBOOT_ADT_TIMEBASE_H
#define DARWINBOOT_ADT_TIMEBASE_H

typedef struct {
  UINTN  CpusNodes;
  UINTN  RunningCpus;
  UINTN  TimebaseOffset;
} ADT_TIMEBASE_SCAN;

STATIC
BOOLEAN
AdtTimebaseNode (
  CONST UINT8       *Data,
  UINTN             Size,
  UINTN             *Offset,
  UINTN             Depth,
  BOOLEAN           ParentIsRoot,
  BOOLEAN           ParentIsCpus,
  ADT_TIMEBASE_SCAN *Scan
  )
{
  UINT32      Properties;
  UINT32      Children;
  UINT32      Length;
  UINTN       Index;
  UINTN       StateCount;
  UINTN       TimebaseCount;
  UINTN       TimebaseOffset;
  UINTN       TimebaseLength;
  CONST UINT8 *NodeName;
  UINTN       NodeNameLength;
  CONST UINT8 *State;
  UINTN       StateLength;
  BOOLEAN     IsCpusNode;
  BOOLEAN     IsRunning;

  if ((Depth > 64) || (*Offset > Size) || (Size - *Offset < 8)) { return FALSE; }
  Properties = ReadUnaligned32 ((CONST UINT32 *)(Data + *Offset));
  Children = ReadUnaligned32 ((CONST UINT32 *)(Data + *Offset + 4));
  *Offset += 8;
  if (Properties > (Size - *Offset) / 36) { return FALSE; }

  NodeName = NULL;
  NodeNameLength = 0;
  State = NULL;
  StateLength = 0;
  StateCount = 0;
  TimebaseCount = 0;
  TimebaseOffset = MAX_UINTN;
  TimebaseLength = 0;

  for (Index = 0; Index < Properties; Index++) {
    if (Size - *Offset < 36) { return FALSE; }
    if (ScanMem8 (Data + *Offset, 32, 0) == NULL) { return FALSE; }
    Length = ReadUnaligned32 ((CONST UINT32 *)(Data + *Offset + 32));
    if (Length > Size - *Offset - 36) { return FALSE; }

    if (AsciiStrCmp ((CONST CHAR8 *)(Data + *Offset), "name") == 0) {
      if (NodeName != NULL) { return FALSE; }
      NodeName = Data + *Offset + 36;
      NodeNameLength = Length;
    } else if (ParentIsCpus &&
               (AsciiStrCmp ((CONST CHAR8 *)(Data + *Offset), "state") == 0)) {
      StateCount++;
      if (StateCount > 1) { return FALSE; }
      State = Data + *Offset + 36;
      StateLength = Length;
    } else if (ParentIsCpus &&
               (AsciiStrCmp ((CONST CHAR8 *)(Data + *Offset), "timebase-frequency") == 0)) {
      TimebaseCount++;
      if (TimebaseCount > 1) { return FALSE; }
      TimebaseOffset = *Offset + 36;
      TimebaseLength = Length;
    }

    *Offset += 36 + Length;
    if (*Offset > MAX_UINTN - 3) { return FALSE; }
    *Offset = ALIGN_VALUE (*Offset, 4);
    if (*Offset > Size) { return FALSE; }
  }

  IsCpusNode = (Depth == 1) && ParentIsRoot && (NodeNameLength == sizeof ("cpus")) &&
               (NodeName != NULL) && (CompareMem (NodeName, "cpus", sizeof ("cpus")) == 0);
  if (IsCpusNode) {
    Scan->CpusNodes++;
    if (Scan->CpusNodes > 1) { return FALSE; }
  }

  IsRunning = ParentIsCpus && (StateCount == 1) && (StateLength == sizeof ("running")) &&
              (CompareMem (State, "running", sizeof ("running")) == 0);
  if (IsRunning) {
    if ((TimebaseCount != 1) || (TimebaseLength != sizeof (UINT32))) { return FALSE; }
    Scan->RunningCpus++;
    if (Scan->RunningCpus > 1) { return FALSE; }
    Scan->TimebaseOffset = TimebaseOffset;
  }

  if (Children > (Size - *Offset) / 8) { return FALSE; }
  for (Index = 0; Index < Children; Index++) {
    if (!AdtTimebaseNode (Data, Size, Offset, Depth + 1, Depth == 0, IsCpusNode, Scan)) { return FALSE; }
  }
  return TRUE;
}

STATIC
BOOLEAN
AdtPatchRunningCpuTimebase (
  IN OUT UINT8 *Data,
  IN UINTN     Size,
  IN UINT64    CounterFrequency
  )
{
  UINTN             Offset;
  ADT_TIMEBASE_SCAN Scan;

  if ((CounterFrequency == 0) || (CounterFrequency > MAX_UINT32)) { return FALSE; }
  Offset = 0;
  ZeroMem (&Scan, sizeof (Scan));
  Scan.TimebaseOffset = MAX_UINTN;
  if (!AdtTimebaseNode (Data, Size, &Offset, 0, FALSE, FALSE, &Scan) || (Offset != Size) ||
      (Scan.CpusNodes != 1) || (Scan.RunningCpus != 1) || (Scan.TimebaseOffset == MAX_UINTN)) {
    return FALSE;
  }
  WriteUnaligned32 ((UINT32 *)(Data + Scan.TimebaseOffset), (UINT32)CounterFrequency);
  return TRUE;
}

#endif
