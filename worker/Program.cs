using DotNetEnv;
using Microsoft.Data.SqlClient;
using Npgsql;

// Copies 4 PostGIS summary views into the SQL Server reporting tables.
// Run from the project folder: dotnet run --project worker

// 1. Read the settings from .env (passwords stay out of the code)
Env.TraversePath().Load();

string postgisText =
    $"Host={Setting("PG_HOST")};Port={Setting("PG_PORT")};" +
    $"Database={Setting("PG_DB")};Username={Setting("PG_USER")};" +
    $"Password={Setting("PG_PASSWORD")}";

string sqlServerText =
    $"Server={Setting("MSSQL_HOST")},{Setting("MSSQL_PORT")};" +
    $"Database={Setting("MSSQL_DB")};User Id={Setting("MSSQL_USER")};" +
    $"Password={Setting("MSSQL_PASSWORD")};" +
    "TrustServerCertificate=True";  // the container uses a home-made certificate

// 2. Connect to both databases
using var postgis = new NpgsqlConnection(postgisText);
postgis.Open();
Console.WriteLine("Connected to PostGIS");

using var sqlServer = new SqlConnection(sqlServerText);
sqlServer.Open();
Console.WriteLine("Connected to SQL Server");

// 3. One transaction: all 4 tables are copied, or none
using var transaction = sqlServer.BeginTransaction();

// 4. Area by year
var empty = new SqlCommand("TRUNCATE TABLE rpt.AreaByYear", sqlServer, transaction);
empty.ExecuteNonQuery();

var read = new NpgsqlCommand(
    "SELECT year, patches, area_ha FROM results.v_area_by_year", postgis);
var reader = read.ExecuteReader();
int count = 0;
while (reader.Read())
{
  var insert = new SqlCommand(
      "INSERT INTO rpt.AreaByYear (Year, Patches, AreaHa) " +
      "VALUES (@year, @patches, @area)",
      sqlServer, transaction);
  insert.Parameters.AddWithValue("@year", reader["year"]);
  insert.Parameters.AddWithValue("@patches", reader["patches"]);
  insert.Parameters.AddWithValue("@area", reader["area_ha"]);
  insert.ExecuteNonQuery();
  count = count + 1;
}
reader.Close();  // PostGIS answers one query at a time: close before the next
Console.WriteLine($"rpt.AreaByYear: {count} rows");

// 5. Change by year
empty = new SqlCommand("TRUNCATE TABLE rpt.ChangeByYear", sqlServer, transaction);
empty.ExecuteNonQuery();

read = new NpgsqlCommand(
    "SELECT from_year, to_year, gain_ha, loss_ha, net_ha FROM results.v_change_by_year",
    postgis);
reader = read.ExecuteReader();
count = 0;
while (reader.Read())
{
  var insert = new SqlCommand(
      "INSERT INTO rpt.ChangeByYear (FromYear, ToYear, GainHa, LossHa, NetHa) " +
      "VALUES (@from, @to, @gain, @loss, @net)",
      sqlServer, transaction);
  insert.Parameters.AddWithValue("@from", reader["from_year"]);
  insert.Parameters.AddWithValue("@to", reader["to_year"]);
  insert.Parameters.AddWithValue("@gain", reader["gain_ha"]);
  insert.Parameters.AddWithValue("@loss", reader["loss_ha"]);
  insert.Parameters.AddWithValue("@net", reader["net_ha"]);
  insert.ExecuteNonQuery();
  count = count + 1;
}
reader.Close();
Console.WriteLine($"rpt.ChangeByYear: {count} rows");

// 6. Quality check summary
empty = new SqlCommand("TRUNCATE TABLE rpt.QaSummary", sqlServer, transaction);
empty.ExecuteNonQuery();

read = new NpgsqlCommand(
    "SELECT year, scenes, passed, failed FROM ops.v_qa_summary", postgis);
reader = read.ExecuteReader();
count = 0;
while (reader.Read())
{
  var insert = new SqlCommand(
      "INSERT INTO rpt.QaSummary (Year, Scenes, Passed, Failed) " +
      "VALUES (@year, @scenes, @passed, @failed)",
      sqlServer, transaction);
  insert.Parameters.AddWithValue("@year", reader["year"]);
  insert.Parameters.AddWithValue("@scenes", reader["scenes"]);
  insert.Parameters.AddWithValue("@passed", reader["passed"]);
  insert.Parameters.AddWithValue("@failed", reader["failed"]);
  insert.ExecuteNonQuery();
  count = count + 1;
}
reader.Close();
Console.WriteLine($"rpt.QaSummary: {count} rows");

// 7. Slurm job stats
empty = new SqlCommand("TRUNCATE TABLE rpt.JobStats", sqlServer, transaction);
empty.ExecuteNonQuery();

read = new NpgsqlCommand(
    "SELECT step, runs, failed, avg_seconds, total_cpu_seconds, last_run " +
    "FROM ops.v_job_stats",
    postgis);
reader = read.ExecuteReader();
count = 0;
while (reader.Read())
{
  var insert = new SqlCommand(
      "INSERT INTO rpt.JobStats (Step, Runs, Failed, AvgSeconds, TotalCpuSeconds, LastRun) " +
      "VALUES (@step, @runs, @failed, @avg, @cpu, @last)",
      sqlServer, transaction);
  insert.Parameters.AddWithValue("@step", reader["step"]);
  insert.Parameters.AddWithValue("@runs", reader["runs"]);
  insert.Parameters.AddWithValue("@failed", reader["failed"]);
  insert.Parameters.AddWithValue("@avg", reader["avg_seconds"]);
  insert.Parameters.AddWithValue("@cpu", reader["total_cpu_seconds"]);
  insert.Parameters.AddWithValue("@last", reader["last_run"]);
  insert.ExecuteNonQuery();
  count = count + 1;
}
reader.Close();
Console.WriteLine($"rpt.JobStats: {count} rows");

// 8. Save all 4 tables together
transaction.Commit();
Console.WriteLine("Done: all 4 reporting tables reloaded");


// Reads one setting from .env, and stops with a clear message if it's missing
string Setting(string name)
{
  string? value = Environment.GetEnvironmentVariable(name);
  if (string.IsNullOrEmpty(value))
  {
    throw new Exception($"{name} is not set in .env");
  }
  return value;
}
