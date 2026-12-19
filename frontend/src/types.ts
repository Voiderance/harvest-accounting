export type DecimalString = string;
export type Reason = "spoilage" | "damage" | "other";
export type Crop = { id: number; name: string };
export type StorageLocation = Crop & {
  note: string;
  remaining_quantity: DecimalString;
};
export type Totals = {
  initial_quantity: DecimalString;
  sold_quantity: DecimalString;
  lost_quantity: DecimalString;
  remaining_quantity: DecimalString;
  loss_percent: DecimalString;
  loss_cost: DecimalString;
};
export type Batch = Totals & {
  id: number;
  crop_id: number;
  crop_name: string;
  storage_id: number;
  storage_name: string;
  harvest_date: string;
  unit_cost: DecimalString;
  has_movements: boolean;
};
export type Movement = {
  id: number;
  batch_id: number;
  operation_type: "sale" | "loss";
  quantity: DecimalString;
  operation_date: string;
  loss_reason: Reason | null;
  comment: string;
};
export type BatchDetails = Batch & { movements: Movement[] };
export type ReasonLoss = { reason: Reason; quantity: DecimalString };
export type Report = {
  totals: Totals;
  batches: Batch[];
  loss_by_reason: ReasonLoss[];
};
export type Dashboard = {
  totals: Totals;
  loss_by_crop: {
    crop_id: number;
    crop_name: string;
    quantity: DecimalString;
  }[];
  loss_by_reason: ReasonLoss[];
};
export type Directories = { crops: Crop[]; locations: StorageLocation[] };
export const reasons: Record<Reason, string> = {
  spoilage: "Порча",
  damage: "Повреждение",
  other: "Другая причина",
};
