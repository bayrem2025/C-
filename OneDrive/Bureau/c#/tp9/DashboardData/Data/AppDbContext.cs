using DashboardData.Models;
using Microsoft.EntityFrameworkCore;

namespace DashboardData.Data;

public class AppDbContext : DbContext
{
    public AppDbContext(DbContextOptions<AppDbContext> options) : base(options) { }

    public DbSet<SensorData> Sensors { get; set; }
    public DbSet<Location> Locations { get; set; }
}
