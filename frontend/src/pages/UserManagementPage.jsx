import { useEffect, useState } from "react";
import { Shield, UserPlus, Users } from "lucide-react";
import { apiRequest } from "../api/client";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";

export default function UserManagementPage() {
  const { user: currentUser } = useAuth();
  const { showToast } = useToast();

  const [users, setUsers] = useState([]);
  const [loading, setLoading] = useState(true);
  const [creating, setCreating] = useState(false);
  const [form, setForm] = useState({
    full_name: "",
    username: "",
    email: "",
    role: "operator",
    department: "District Digitization Cell",
    password: "",
  });

  const loadUsers = async () => {
    try {
      const res = await apiRequest("/users");
      setUsers(res.users || []);
    } catch (err) {
      showToast(err.message, "error");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadUsers();
  }, []);

  const handleCreateUser = async (e) => {
    e.preventDefault();
    setCreating(true);
    try {
      await apiRequest("/users", {
        method: "POST",
        body: JSON.stringify(form),
      });
      showToast("User account created.", "success");
      setForm({
        full_name: "",
        username: "",
        email: "",
        role: "operator",
        department: "District Digitization Cell",
        password: "",
      });
      loadUsers();
    } catch (err) {
      showToast(err.message, "error");
    } finally {
      setCreating(false);
    }
  };

  const handleUpdateUser = async (targetUser, patch) => {
    try {
      const res = await apiRequest(`/users/${targetUser.id}`, {
        method: "PATCH",
        body: JSON.stringify(patch),
      });
      setUsers((prev) => prev.map((u) => (u.id === res.user.id ? res.user : u)));
      showToast("User updated.", "success");
    } catch (err) {
      showToast(err.message, "error");
    }
  };

  return (
    <div className="space-y-6">
      <div className="gov-card p-5">
        <div className="flex items-center gap-3">
          <div className="rounded-xl bg-navy-50 p-2.5 text-navy-800">
            <Users className="h-5 w-5" />
          </div>
          <div>
            <h2 className="text-lg font-bold text-navy-900">User &amp; Role Management</h2>
            <p className="text-xs text-slate-500">
              Manage Administrator and Data Entry Operator permissions across revenue departments.
            </p>
          </div>
        </div>
      </div>

      <div className="grid gap-6 lg:grid-cols-12">
        <form onSubmit={handleCreateUser} className="gov-card p-5 lg:col-span-4">
          <div className="flex items-center gap-2 border-b border-slate-100 pb-3">
            <UserPlus className="h-4 w-4 text-navy-700" />
            <h3 className="text-sm font-semibold text-navy-900">Add New Personnel</h3>
          </div>
          <div className="mt-4 space-y-3">
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-600">Full Name</label>
              <input
                type="text"
                required
                value={form.full_name}
                onChange={(e) => setForm({ ...form, full_name: e.target.value })}
                className="gov-input"
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-600">Username</label>
              <input
                type="text"
                required
                value={form.username}
                onChange={(e) => setForm({ ...form, username: e.target.value })}
                className="gov-input"
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-600">Email</label>
              <input
                type="email"
                required
                value={form.email}
                onChange={(e) => setForm({ ...form, email: e.target.value })}
                className="gov-input"
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-600">Role</label>
              <select
                value={form.role}
                onChange={(e) => setForm({ ...form, role: e.target.value })}
                className="gov-input"
              >
                <option value="operator">Data Entry Operator</option>
                <option value="admin">Administrator</option>
              </select>
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-600">Department</label>
              <input
                type="text"
                value={form.department}
                onChange={(e) => setForm({ ...form, department: e.target.value })}
                className="gov-input"
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-600">Initial Password</label>
              <input
                type="password"
                required
                minLength={6}
                value={form.password}
                onChange={(e) => setForm({ ...form, password: e.target.value })}
                className="gov-input"
              />
            </div>
            <button type="submit" disabled={creating} className="gov-btn-primary w-full">
              {creating ? "Creating..." : "Create User"}
            </button>
          </div>
        </form>

        <div className="gov-card overflow-hidden lg:col-span-8">
          <div className="border-b border-slate-100 px-5 py-4">
            <h3 className="text-sm font-semibold text-navy-900">Registered Portal Users ({users.length})</h3>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="bg-slate-50 text-xs font-semibold uppercase text-slate-500">
                <tr>
                  <th className="px-4 py-3">User</th>
                  <th className="px-4 py-3">Department</th>
                  <th className="px-4 py-3">Role</th>
                  <th className="px-4 py-3">Status</th>
                  <th className="px-4 py-3 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {loading ? (
                  <tr>
                    <td colSpan={5} className="px-4 py-8 text-center text-slate-500">
                      Loading users...
                    </td>
                  </tr>
                ) : (
                  users.map((u) => {
                    const isSelf = u.id === currentUser?.id;
                    return (
                      <tr key={u.id} className="hover:bg-slate-50">
                        <td className="px-4 py-3">
                          <p className="font-semibold text-slate-900">{u.full_name}</p>
                          <p className="text-xs text-slate-500">
                            @{u.username} &bull; {u.email}
                          </p>
                        </td>
                        <td className="px-4 py-3 text-xs text-slate-600">{u.department}</td>
                        <td className="px-4 py-3">
                          <select
                            disabled={isSelf}
                            value={u.role}
                            onChange={(e) => handleUpdateUser(u, { role: e.target.value })}
                            className="rounded-md border border-slate-300 bg-white px-2 py-1 text-xs font-medium disabled:opacity-60"
                          >
                            <option value="admin">Administrator</option>
                            <option value="operator">Data Entry Operator</option>
                          </select>
                        </td>
                        <td className="px-4 py-3">
                          <span
                            className={`inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-xs font-semibold ${
                              u.is_active ? "bg-emerald-50 text-emerald-700" : "bg-red-50 text-red-700"
                            }`}
                          >
                            <Shield className="h-3 w-3" />
                            {u.is_active ? "Active" : "Inactive"}
                          </span>
                        </td>
                        <td className="px-4 py-3 text-right">
                          <button
                            type="button"
                            disabled={isSelf}
                            onClick={() => handleUpdateUser(u, { is_active: !u.is_active })}
                            className="gov-btn-secondary px-2.5 py-1 text-xs"
                          >
                            {u.is_active ? "Deactivate" : "Activate"}
                          </button>
                        </td>
                      </tr>
                    );
                  })
                )}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </div>
  );
}
