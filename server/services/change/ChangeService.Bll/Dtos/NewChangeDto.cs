namespace ChangeService.Bll.Dtos;

public sealed record NewChangeDto(string Title, string Description, string RiskLevel, int ConfigurationItemId);
