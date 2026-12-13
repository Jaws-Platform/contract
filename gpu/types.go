// Package gpu defines the managed GPU v1 records. The HCL preview is not a
// Plan. Only a protected installation resolves identities and immutable pins.
// All times are UTC Unix seconds and all prices are integer micro-USD.
package gpu

const Media = "application/vnd.jaws.gpu.v1+json"

type Object struct {
	Role, Key, Version, SHA256 string
	Bytes                      int64
}

type Snapshot struct {
	ID, Dataset, Producer, Split string
	Rows                         int64
	Audit                        string
	Members                      []Object
}

type Field struct {
	Type    string  `json:"type"`
	Minimum float64 `json:"minimum"`
	Maximum float64 `json:"maximum"`
}

// Schema deliberately supports a closed, flat numeric JSON Schema subset.
// Reject unsupported keywords, references, implicit defaults and extra fields.
type Schema struct {
	Type       string           `json:"type"`
	Additional bool             `json:"additionalProperties"`
	Required   []string         `json:"required"`
	Properties map[string]Field `json:"properties"`
}

type Trainer struct {
	Image, Source, Build, Locks, Entry, Executable, Test, TestDigest, Fixture, FixtureDigest string
	Runtime, Format, ModelFormat, SchemaDigest                                               string
	Schema, Coverage                                                                         Schema
	Inputs, State, Results                                                                   map[string]int
	Next                                                                                     int64
}

type Profile struct {
	Name, Revision, Market, Instance, Queue, Definition, Role, Runtime, Image string
	Environments                                                              []string
	GPUs, CPU, MemoryMiB, DiskGiB, NativeAttempts                             int
	Wall, Compute                                                             int64
	Retries                                                                   *int64
}

type Price struct {
	Source, Currency, Exclusions                             string
	At, Until, Hourly, Conservative, Drain, Hosts, Allowance int64
}

type Binding struct {
	Optional                                                                                      []string
	Project, Repository, Policy, ProjectRevision, Commit, Region, Account, AccountID, Environment string
	Train, Qualify, Assigned, Issuer, Output, Checkpoints, Scratch, Bucket                        string
	Window, Margin, Minimum                                                                       int64
	Trainer                                                                                       Trainer
}

type Access struct {
	Users, Groups []string
}

type Principal struct {
	Human                         bool
	Key                           []byte
	Groups, Jobs                  []string
	Read, Download, Worker, Owner bool
}

type Policy struct {
	Binding              Binding
	TestProfile          Profile
	Profiles             map[string]Profile
	Prices               map[string]Price
	Files                map[string]string
	Dataset              Snapshot
	Manifest             Object
	Slots                int
	Approvers, Reviewers Access
	People               map[string]Principal
	SpendKey, ProofKey   []byte
	Revoked              map[string]bool
}

type Enrollment struct {
	Policy    Policy
	Signature []byte
}

type Pass struct {
	ProviderA, ProviderB                                string
	Operation, Scope, HostA, HostB, Reference, Restored string
	Evidence                                            Object
	Checkpoint                                          Object
	Next, Completed                                     int64
	Negative, Passed                                    bool
	Signature                                           []byte
}

type Context struct {
	Now        int64
	Enrollment Enrollment
	Proof      *Pass
	Occupied   int
}

type Selection struct {
	Job, Profile, Snapshot, Path string
	Raw                          []byte
	Wall, Compute, Retries       *int64
}

type Plan struct {
	Kind                                       string
	Binding                                    Binding
	Choice                                     Selection
	Profile                                    Profile
	Price                                      Price
	Wall, Compute, Retries, Estimate, Exposure int64
	FileHash, EffectiveHash                    string
	Config                                     map[string]float64
	Dataset                                    *Snapshot
	Manifest                                   *Object
	Proof                                      *Pass
}

func (p Plan) Qualification() bool { return p.Kind == "restore-qualification" }

type Decision struct {
	Project, Job, Request, Plan, Actor, ID string
	Approved                               bool
	At, Before                             int64
	Signature                              []byte
}

type Grant struct {
	Decision      Decision
	Until, Amount int64
	Signature     []byte
}

type Submission struct {
	Request string
	Plan    Plan
}

type Approval struct {
	Submission Submission
	Grant      Grant
}

type Receipt struct {
	QueuePosition, SlotLimit       int
	ID, Submitter, Request, Digest string
	Accepted, Deadline, Order      int64
	Plan                           Plan
	Grant                          Grant
}

type Checkpoint struct {
	Manifest Object
	Ordinal  int
	Step     int64
}

type Review struct {
	Actor, Project, Operation, Plan, Config, Provider string
	Version, At, Deadline, Remaining                  int64
	Next                                              int
	Checkpoint                                        Checkpoint
	Signature                                         []byte
}

type Scope struct {
	Project, Campaign, Lineage, Compatibility string
}

type Manifest struct {
	Scope                                        Scope
	Ordinal                                      int
	Step, Next                                   int64
	Parts                                        []Object
	Format, Plan, Image, Config, Dataset, Parent string
	Checks                                       map[string]bool
}

type Result struct {
	Receipt  Receipt
	Ordinal  int
	Manifest Object
	Parts    []Object
	Parent   string
}

type Attempt struct {
	Predecessor                              string
	Ordinal                                  int
	Reserved, Timeout, Cutoff, Created, Used int64
	Restore                                  *Checkpoint
	Review                                   *Review
	HostA, Reference                         string
}

type Request struct {
	Project, Operation, Correlation, Grant, Plan, Name, Region, AccountID string
	Profile                                                               Profile
	Attempt                                                               Attempt
	Inputs, Outputs, Recovery                                             string
}

type Claim struct {
	Receipt                 Receipt
	Action, Provider, Token string
	Version, Lease          int64
	Attempt                 Attempt
}

type Confirm struct {
	Version int64
	Token   string
}

type Report struct {
	LossHost                                  string
	LossAt                                    int64
	Contradictory, WriterFenced, NeverStarted bool
	Confirm
	Ordinal                                             int
	Provider, State, Host, Reference, Failure, Restored string
	Started, Stopped, FirstStep, Progress               int64
	Drained, CapacityLoss, Verified                     bool
	Checkpoint                                          *Checkpoint
	Proof                                               *Pass
	Model                                               *Object
	Parts                                               []Object
}

type Status struct {
	Review                                                                                 *Review
	AttemptsLeft                                                                           int64
	NextCheck                                                                              int64
	Cleanup                                                                                string
	Receipt                                                                                Receipt
	Version, Order, Used, Reserved, Remaining, Progress, Observed, Provisional, ActiveCost int64
	State, Reason, Provider, CancelledBy, Reviewer                                         string
	Slot, Outstanding                                                                      bool
	Ordinal, RetriesUsed, Occupied, Position                                               int
	Checkpoint                                                                             *Checkpoint
	Proof                                                                                  *Pass
	Model                                                                                  *Object
}

type Event struct {
	Version, At, Used, Reserved            int64
	Ordinal                                int
	Actor, Action, State, Reason, Provider string
}
