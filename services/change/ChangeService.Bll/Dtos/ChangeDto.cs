namespace ChangeService.Bll.Dtos;

public sealed record ChangeDto(
    int Id,
    string Title,
    string Description,
    string Status,
    string RiskLevel,
    int ConfigurationItemId);
