import { FileText } from "lucide-react";
import { useState } from "react";
import {
  Badge,
  Button,
  Card,
  Drawer,
  EmptyState,
  FormField,
  Modal,
  PageHeader,
  RiskBadge,
  Stat,
  Table,
  Tabs,
  Toast,
} from "../components/ui/index.js";

const MODULES = ["citizen", "lawyer", "admin"];

export default function DevStylePage() {
  const [module, setModule] = useState("citizen");
  const [tab, setTab] = useState("overview");
  const [modalOpen, setModalOpen] = useState(false);
  const [drawerOpen, setDrawerOpen] = useState(false);

  return (
    <main className="mx-auto flex w-full max-w-public flex-col gap-8 px-4 py-8 sm:px-6">
      <PageHeader
        eyebrow="DEV ONLY"
        title="Civic Clarity Design System"
        subtitle="Preview all shared UI components across citizen, lawyer, and admin accents."
        module={module}
        serif
        actions={
          <div className="flex flex-wrap gap-2">
            {MODULES.map((m) => (
              <Button
                key={m}
                module={m}
                variant={module === m ? "primary" : "secondary"}
                onClick={() => setModule(m)}
              >
                {m}
              </Button>
            ))}
          </div>
        }
      />

      <Card module={module} className="p-6">
        <h2 className="mb-4 text-lg font-semibold text-ink">Buttons & Badges</h2>
        <div className="flex flex-wrap items-center gap-3">
          <Button module={module}>Primary</Button>
          <Button module={module} variant="secondary">Secondary</Button>
          <Button module={module} variant="ghost">Ghost</Button>
          <Button module={module} variant="destructive">Destructive</Button>
          <Button module={module} variant="warn">Warn</Button>
        </div>
        <div className="mt-5 flex flex-wrap items-center gap-2">
          <Badge module={module}>Module badge</Badge>
          <Badge module={module} tone="neutral">Neutral</Badge>
          <Badge module={module} tone="highlight">Highlight</Badge>
          <Badge module={module} tone="warn">ADMIN</Badge>
          <RiskBadge level="green" />
          <RiskBadge level="yellow" />
          <RiskBadge level="red" />
        </div>
      </Card>

      <div className="grid gap-4 sm:grid-cols-3">
        <Stat module={module} label="Documents" value="128" hint="Last 30 days" accentBadge />
        <Stat module={module} label="Median time" value="14s" hint="Processing speed" />
        <Stat module={module} label="Languages" value="EN · తె" hint="Bilingual UI" />
      </div>

      <Card module={module} className="p-6">
        <Tabs
          module={module}
          activeKey={tab}
          onChange={setTab}
          tabs={[
            { key: "overview", label: "Overview" },
            { key: "forms", label: "Forms & Table" },
            { key: "overlays", label: "Overlays" },
          ]}
        />
        <div className="mt-4 flex flex-col gap-4">
          <FormField
            id="style-input"
            label="Sample input"
            hint="48px touch target with 3px module focus ring."
            module={module}
            required
          >
            <input id="style-input" className="ui-input" placeholder="Enter value" />
          </FormField>
          <Toast module={module} message="Saved preference successfully." tone="success" />
          <Table
            columns={[
              { key: "name", header: "Item" },
              { key: "status", header: "Status" },
            ]}
            rows={[
              { id: "1", name: "Rent Agreement", status: "Ready" },
              { id: "2", name: "Legal Notice", status: "Review" },
            ]}
          />
          <div className="flex flex-wrap gap-3">
            <Button module={module} onClick={() => setModalOpen(true)}>Open modal</Button>
            <Button module={module} variant="secondary" onClick={() => setDrawerOpen(true)}>
              Open drawer
            </Button>
          </div>
        </div>
      </Card>

      <EmptyState
        module={module}
        icon={FileText}
        title="No records yet"
        description="Empty states share consistent icon framing and spacing."
        action={<Button module={module}>Add item</Button>}
      />

      <Modal
        open={modalOpen}
        title="Sample modal"
        module={module}
        onClose={() => setModalOpen(false)}
        footer={<Button module={module} onClick={() => setModalOpen(false)}>Done</Button>}
      >
        Modal body content with Escape key support.
      </Modal>

      <Drawer
        open={drawerOpen}
        title="Sample drawer"
        module={module}
        onClose={() => setDrawerOpen(false)}
      >
        Drawer panel content.
      </Drawer>
    </main>
  );
}
