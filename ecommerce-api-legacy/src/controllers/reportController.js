'use strict';

class ReportController {
  constructor(reportService) {
    this.reportService = reportService;
  }

  async financialReport(req, res, next) {
    try {
      return res.status(200).json(await this.reportService.financial());
    } catch (error) {
      return next(error);
    }
  }
}

module.exports = { ReportController };
