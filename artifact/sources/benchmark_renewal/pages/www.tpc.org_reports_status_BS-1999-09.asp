
<html>
<head>
	<title>Transaction Processing Performance Council</title>
    <script language="JavaScript" src="http://www.tpc.org/tpc_common_library/nav.js" type="text/javascript"></script>
	<link rel="STYLESHEET" type="text/css" href="http://www.tpc.org/tpc_common_library/css/main.css">
</head>
<body marginwidth="0" marginheight="0">
<a name="top" />
<table width="100%" height="100%" border="0" cellpadding="0" cellspacing="0">
<!-- *****************************************************************************************************************	-->
<!-- 													            													                                                    -->
<!-- File: public_header.inc - header for public website			                                                          -->
<!-- 													            													                                                    -->
<!-- *****************************************************************************************************************  -->
<tr>
  <td colspan="8" height="79">
    <table width="100%" cellpadding="0" border="0" cellspacing="0">
      <tr>
        <td align="left">
          <a href="/default5.asp"><img id="tpc-logo-left" src="/tpc_common_library/images/logo/TPC-reg.gif" width="110" height="60" alt="TPC" border="0" /></a>
        </td>
        <td align="right">
          <img id="tpc-logo-right" src="/tpc_common_library/images/hdr_photo.jpg" width="700" height="60" alt="photo" border="0" />
        </td>
      </tr>
      <tr>
        <td id="tabledata" bgcolor="#336699" class="white" colspan="8" align="center">The TPC defines transaction processing and database benchmarks and delivers trusted results to the industry</td>
      </tr>
    </table>

    <table width="100%">
      <!-- Search -->
      <tr class="color01">
        <td width="70%"></td>
        <td align="right" width="15%">
              <a href="/searchengine/PublicSite/publicsearch.html" class="navhdr">&nbsp;&nbsp;&nbsp;&nbsp;Document Search&nbsp;&nbsp;&nbsp;&nbsp;</a>
        </td>
        <td align="right" width="15%">
          <a href="/Members_Only/TPCWiki/doku.php" class="navhdr">
            &nbsp;&nbsp;&nbsp;&nbsp;Member Login&nbsp;&nbsp;&nbsp;&nbsp;<br /></a>
        </td>
      </tr>
    </table>
  </td>
</tr>

<tr valign="top">
	<td rowspan="2" height="100%" width="5" class="color01"><img src="http://www.tpc.org/tpc_common_library/images/trans.gif" width="5"></td>
	<td rowspan="2" width="150" class="color01">
		<!-- *****************************************************************************************************************	-->
<!-- 													            													                                                    -->
<!-- File: public_nav.inc - left navbar for public website			                                                        -->
<!-- 													            													                                                    -->
<!-- 																												   	                                                        -->
<!-- 																											     	                                                        -->
<!-- AEH 2015/08/19 - Re-Arrange BM section                                                                             -->
<!-- AEH 2013/08/06 - Do not display benchmark results for tpc-c, tpc-e and tpc-h                                       -->
<!-- AEH 2010/04/21 - remove empty row (line 2)											                                                    -->
<!-- *****************************************************************************************************************  -->
<table border="0" cellpadding="0" cellspacing="3" width="150" onkeyup="leftnav_keyup();">

<!--  <span class="nav-group">
    page: &#160;StatusReport<br />
    navexpand: &#160;aboutTPC<br />    
    Home: &#160;<br /><br />
  </span>
-->

  <!-- Home -->
  <tr>
    <td>&nbsp;&nbsp;&nbsp;&nbsp;</td>
    <td width="141">
      <a href="/default5.asp" class="navhdr">Home</a><br />
      
	  </td>
  </tr>


 <!-- About the TPC -->
<tr>
	<td valign="top">
		<a href="JavaScript:void(0);" onclick="return ToggleDisplay(maboutbtn, maboutitems);">
			
        <img src="/tpc_common_library/images/nav_plus.gif" height="9" width="9" id="maboutbtn" class="clsimgbutton" alt="" border="0" />
      
		</a>
	</td>
	<td valign="top">
		<a href="/information/about/history5.asp" class="navhdr">About the TPC</a><br />
		<div id="maboutitems" class="navitem">
      <script type="text/javascript">maboutitems.style.display='none';</script><a href="/information/who/whoweare5.asp">Who We Are</a><br /><a href="/information/about/contact5.asp">Contact Us</a><br /><a href="/information/privacy5.asp">Privacy Policy</a><br /><a href="/information/about/mailinglist_signup5.asp">Stay Connected</a><br /><a href="/information/about/press5.asp">Press</a><br /><a href="/information/about/faq-generic5.asp">TPC FAQ</a><br /><a href="/information/about/history5.asp">History</a><br />
      <hr/>
    </div>
	</td>
</tr>

<tr>
  <!-- Benchmarks -->
  <td valign="top">
      <a href="JavaScript:void(0);" onclick="return ToggleDisplay(mbenchbtn, mbenchitems);">
      	
          <img src="/tpc_common_library/images/nav_plus.gif" height="9" width="9" id="mbenchbtn" class="clsimgbutton" alt="" border="0" />
        
      </a>
  </td>
  <td valign="top">
 	<a href="/information/benchmarks5.asp" class="navhdr">Benchmarks</a><br />
	<div id="mbenchitems" class="navitem">
      <script type="text/javascript">mbenchitems.style.display='none';</script>
      <div class="navsubitem">Enterprise BMs</div>		
      <a href="/tpcc/default5.asp">TPC-C</a><br /><a href="/tpcdi/default5.asp">TPC-DI</a><br /><a href="/tpcds/default5.asp">TPC-DS</a><br /><a href="/tpce/default5.asp">TPC-E</a><br /><a href="/tpch/default5.asp">TPC-H</a><br /><a href="/tpcvms/default5.asp">TPC-VMS</a><br />
      <hr /><div class="navsubitem">Express BMs</div>
      <a href="/tpcx-bb/default5.asp">TPCx-BB</a><br /><a href="/tpcx-hci/default5.asp">TPCx-HCI</a><br /><a href="/tpcx-hs/default5.asp">TPCx-HS</a><br /><a href="/tpcx-iot/default5.asp">TPCx-IoT</a><br /><a href="/tpcx-v/default5.asp">TPCx-V</a><br />
              <hr /><div class="navsubitem">Common Specifications</div>
      <a href="/pricing/default5.asp">TPC-Pricing</a><br /><a href="/tpc_energy/default5.asp">TPC-Energy</a><br />
      
      <!-- <hr /><div class="navsubitem">Under Development</div> -->
      
      <hr /><div class="navsubitem">Obsolete BMs</div>
      <a href="/tpca/default5.asp">TPC-A</a><br /><a href="/tpc_app/default5.asp">TPC-App</a><br /><a href="/tpcb/default5.asp">TPC-B</a><br /><a href="/tpcd/default5.asp">TPC-D</a><br /><a href="/tpcr/default5.asp">TPC-R</a><br /><a href="/tpcw/default5.asp">TPC-W</a><br />

      <hr /><div class="navsubitem"><a href="/information/other/submit_results5.asp">Submission Checklist</a></div>
      <hr/>       
	</div>
  </td>
</tr>

  <!-- Newsletter -->
  <tr>
    <td>&nbsp;&nbsp;&nbsp;&nbsp;</td>
    <td width="141">
      <a href="/reports/status/default5.asp" class="navhdr">&nbsp;Newsletter</a><br />
	  </td>
  </tr>

    <!-- Join -->
    <tr>
      <td>&nbsp;&nbsp;&nbsp;&nbsp;</td>
      <td width="141">
        <a href="/information/about/join5.asp" class="navhdr">&nbsp;Join the TPC</a><br />
      </td>
    </tr>



    <!-- Downloads -->
  <tr>
    <td>&nbsp;&nbsp;&nbsp;&nbsp;</td>
    <td width="141">
      <a href="/TPC_Documents_Current_Versions/current_specifications5.asp" class="navhdr">&nbsp;Downloads</a><br />
	  </td>
  </tr>
  

  <!-- Technical Articles -->
  <tr>
	<td>&nbsp;&nbsp;&nbsp;&nbsp;</td>
	<td width="141">
		<a href="/information/other/techarticles5.asp" class="navhdr">&nbsp;Technical Articles</a><br />
	</td>
</tr>


 <!-- TPCTC -->
<tr>
  <td>&nbsp;&nbsp;&nbsp;&nbsp;</td>
  <td width="141"><a href="/tpctc/default5.asp" class="navhdr">&nbsp;TPCTC</a><br /></td>
</tr>

  <!-- Performance Pulse -->
<tr>
  <td>&nbsp;&nbsp;&nbsp;&nbsp;</td>
  <td width="141"><a target="new" href="/information/performance_pulse5.asp" class="navhdr">&nbsp;Performance-Pulse</a><br /></td>
</tr>

<tr>
	<td><p></p></td>
</tr>

<!--
  <tr>
    <td colspan="2">
      <br /><br />
      <span class="nav-group">
        page: &#160;StatusReport                <br />
        navexpand: &#160;aboutTPC      <br />
      </span>
    </td>
  </tr>

-->

</table>

	</td>
	<td rowspan="2" width="1" class="color02"><img src="http://www.tpc.org/tpc_common_library/images/trans.gif" width="1" border="0"></td>
	<td rowspan="2" width="10"><img src="http://www.tpc.org/tpc_common_library/images/trans.gif" width="10" border="0"></td>
	<td>
		<!-- BEGIN CONTENT AREA -->
     	<table width="100%" border="0" cellpadding="0" cellspacing="0">
     	<tr>
         	<td><img src="http://www.tpc.org/tpc_common_library/images/trans.gif" height="10" border="0"></td>
    	</tr>
		<tr>
			<td width="100%" valign="top">
				<table border="0" cellpadding="0" cellspacing="0">
				<tr>
					<td><h1>TPC Benchmark Status<br>September 1999</h1></td>
				</tr><tr>
				<td class="IntroText">
	TPC Benchmark Status is published about every two months. 
	The first and primary purpose of the newsletter is to keep interested parties informed about the content, issues, and schedule of the TPC's benchmark development efforts. The second purpose is to invite new members to join these important development efforts. 
	We've already outlined most of the reasons for joining the TPC in another article, <a href="http://www.tpc.org/information/about/join5.asp" style="font-size: 12px;">Why Join</a>.
	To receive the status report by email, please <a href="http://www.tpc.org/information/about/mailinglist_signup5.asp">click here</a>.<br /><br />
</td>

				</tr><tr>
					<td class="yellow">Last Meeting</td>
				</tr><tr>
					<td class="BodyText">The TPC held a General Council meeting August 25th in Portland, Oregon. There were no major new developments at this meeting. The Subcommittee activity that should be highlighted was again related to TPC-W. At the June TPC meeting, the Council approved issuing a draft of the TPC-W benchmark for public and TPC member review. At this meeting, the TPC-W Subcommittee reported back on the comments they received.<br><br></td>
				</tr><tr>
					<td class="yellow">TPC-W Subcommittee</td>
				</tr><tr>
					<td class="BodyText">Jerry Buggert of Unisys, the TPC-W Subcommittee Chair, presented the comments the Subcommittee had received during the company/member review period. During the review period, pro-active efforts were made to contact Ecommerce companies outside the TPC membership to solicit comments. Many of these companies did provide feedback.<br><br></td>
				</tr><tr>
					<td class="BodyText">
						<ul class="squareblk">
						  	<li>The Subcommittee received 175 comments from 20 sources. In summary, there were no &#147;show-stopping&#148; criticisms or holes found in the benchmark workload. The consensus among Subcommittee members was that the TPC-W benchmark could be completed according to the schedule previously submitted to the Council (see schedule below). The Subcommittee addressed all the comments it received:</li>
							<ul>
						    	<li>95 comments considered critical or important.</li>
						    	<li>21 duplicate comments.</li>
						    	<li>59 minor editorial or &quot;desirable&quot; comments.</li>
						    	<li>The Subcommittee addressed 64 comments at this meeting, including all critical comments. Several of these comments focused on the impact of text searches. The common theme was that that typical usage does not require database scans for text searches and that these scans were taking up too much processing time in the benchmark workload. The Subcommittee agreed to minimize the influence of these scans and agreed to allow use of commercially available text search engines (inside or outside of DBMS).</li>
							</ul>
							<li>Jerry also reported on some TPC-W prototype results and identified the following major points:</li>
							<ul>
						    	<li>Most of time on database server spent in text searches and best seller identification.</li>
						    	<li>Number of concurrent users lower than expectation (280 versus 3000 expected).</li>
						    	<li>Very low I/O rate on database server at 100,000 item scale factor.</li>
						    	<li>Significant time spent transferring images from application server.</li>
						    	<li>Security overhead was low.</li>
						    	<li>The current specification was too database-centric, and the Subcommittee agreed to change the specification to allow additional functionality in the application server area. The functionality change was to allow application level caching and to adopt a higher level of security.</li>
							</ul>
						</ul>
					</td>
				</tr><tr>
					<td class="yellow">TPC-W Schedule</td>
				</tr><tr>
					<td class="BodyText">
						<ul class="squareblk">
							<li>7/1999: TPC-W submitted TPC company review.</li>
							<li>10/1999: TPC-W submitted for TPC mail ballot approval.</li>
							<li>12/1999: TPC-W approved as an official TPC benchmark.</li>
							<li>12/1999: TPC-W results can be published.</li>
						</ul>
					</td>
				</tr><tr>
					<td class="yellow">TPC-C Subcommittee</td>
				</tr><tr>
					<td class="BodyText">TPC-C Subcommittee reported on three major items:<br><br></td>
				</tr><tr>
					<td class="BodyText">
						<ol>
							<li>A recommendation to create a new minor revision to the current TPC-C Version 3.4 and move it to Version 3.5 in 60 days. The Subcommittee wanted to clarify the specification's wording to require that pricing, while provided by a specific vendor, should [be obtainable in a majority of the country where it is priced]. The Council approved the Subcommittee's recommendation, and Version 3.5 will become the official version on October 25, 1999.</li>
							<li>Report on progress on the new major Version (Version 4.0), and make a draft of the Version 4.0 benchmark specification, available on the TPC web site for public review and comment.</li>
							<li>Report on the White Paper explaining the changes in Version 4.0. The Subcommittee announced they were publishing a detailed white paper explaining the changes in Version 4.0, which is scheduled for completion in February 2000.</li>
						</ol>
					</td>
				</tr><tr>
					<td class="BodyText">The goals for TPC-C Version 4.0 can be summarized as follows:<br><br></td>
				</tr><tr>
					<td class="BodyText">
						<ul class="squareblk">
							<li>Recalibrate the benchmark.</li>
							<li>Increase transaction CPU requirements by a factor of 10.</li>
							<li>Reduce transaction disk I/O requirements by a factor of 2.</li>
							<li>Move the read to write ratio from approximately 60:40 to 80:20.</li>
							<li>Grow the benchmark.</li>
							<li>Add new features that are representative of today&#146;s OLTP environment.</li>
							<li>Add and/or adjust metrics to improve the relevance of benchmark results.</li>
							<li>Retain existing benchmark strengths.</li>
						</ul>
					</td>
				</tr><tr>
					<td class="BodyText">Recalibrating the benchmark ensures that the tested configurations will be more representative of OLTP environments in the industry. The transactions have been modified to increase in complexity as well as in computational and operational requirements. This in turn will reduce the amount of hardware required and, thus, the cost of generating benchmark results. The pricing requirements will be more realistic, with the number of users in the benchmarked system more closely matching those found in an actual customer setting.<br><br>
						In addition to recalibrating the benchmark, new functions were added that are common in the OLTP environment, but were not part of TPC-C Version 3. Functions such as referential integrity and disk parity protection have been added, and the complexity of the flow of the transactions has been increased. Changes to the transactions have increased the database functionality requirements. In addition to the functional enhancements to the benchmark, improvements have been made to the disclosure requirements to ensure that the results fairly represent the hardware and software measured.<br><br>
						Finally, every effort has been made to retain the positive and still relevant aspects of the previous versions of the TPC-C specification.<br><br>
					</td>
				</tr><tr>
					<td class="yellow">Overview of New Features</td>
				</tr><tr>
					<td class="BodyText">One of the key aspects of improving any application or specification is the introduction of new technologies and requirements. Three new measurement requirements have been added, along with a couple of changes to the reporting requirements. One of the new technology requirements is the introduction of referential integrity. Another is the continuous protection of the durable medium (disks) containing the database. The third requirement is a new approach to defining more realistic workload requirements.<br><br>
						Changes have been made to the database schema, and a new table has been added. The schema changes have been made to support the application and processing requirements of the benchmark, and do not necessarily affect the layout of the database or the data access patterns from TPC-C Version 3. The changes made to the reporting requirements are intended to better predict a system&#146;s ability to continue processing at the level of reported throughput at the end of the day, not just during its &#147;peak&#148; measurement.<br><br>
					</td>
				</tr><tr>
					<td class="yellow">TPC-C Version 4.0 Schedule</td>
				</tr><tr>
					<td class="BodyText">
						<ul class="squareblk">
						  	<li>10/1999: TPC-C Version 4 (V.4) submitted TPC company review.</li>
						  	<li>12/1999: TPC-C V. 4 submitted for TPC mail ballot approval.</li>
						  	<li>2/2000: TPC-C V. 4 approved as an official TPC benchmark.</li>
						  	<li>4/2000: First TPC-C V. 4 results can be published.</li>
						</ul>
					</td>
				</tr><tr>
					<td class="yellow">TPC-R/H Subcommittees</td>
				</tr><tr>
					<td class="BodyText">The TPC-R/H Subcommittees (as you will recall, TPC-R and TPC-H were created when TPC-D was split into two workloads in April, 1999) held a joint meeting. The primary work of the joint subcommittees was to make a recommendation to create a new minor version of each benchmark. In addition to making a few minor editorial changes, the Subcommittees wanted to narrow the range of parameters in one of the TPC-R/H queries (Query 18) to make the benchmarks fairer and results more consistent. The Council approved the Subcommittees' recommendation and thus on October 25, 1999, TPC-H Version 1.1 becomes 1.2 and TPC-R Version 1.0 becomes 1.1.<br><br></td>
				</tr><tr>
					<td class="yellow">The TPC and Public Involvement</td>
				</tr><tr>
					<td class="BodyText">The TPC&#146;s focus continues to be on publishing its new TPC-W 
					benchmark and creating a new major revision of TPC-C (Version 4.). Both benchmark 
					specifications are now available on the TPC web site. The TPC welcomes suggestions 
					on these efforts from any source, so please feel at liberty to send in your comments. 
					Also, it&#146;s important to remember that TPC benchmark specifications are industry 
					standards&#151;any party can run and publish a TPC benchmark. Generating a TPC benchmark 
					is a complex process, but your company doesn&#146;t have to go it alone. There are 
					consultants who are familiar with the benchmarks, and if you need references, please 
					feel free to contact me.<br><br></td>
				</tr>
				<tr><td class="yellow">All Benchmark Status Reports</td><tr>
				<td class="BodyText">
	<ul class="squareblk">
<li>
      2015:
      <a href="BS-2015-05.asp">May</a> /
      <a href="BS-2015-11.asp">November</a>
    </li>
	
<li>
      2014:
      <a href="BS-2014-07.asp">July</a> /
      <a href="BS-2014-11.asp">November</a>

    </li>
<li>
      2013:
      <a href="BS-2013-01.asp">January</a> /
<a href="BS-2013-03.asp">March</a> /
<a href="BS-2013-05.asp">May</a> /
<a href="BS-2013-11.asp"> November </a>
    </li>    
<li>
      2012:
      <a href="BS-2012-06.asp">June</a>

    </li>
		<li>
      2011:
      <a href="BS-2011-05.asp">May</a> /
      <a href="BS-2011-08.asp">August</a> /
      <a href="BS-2011-11.asp">November</a>
    </li>
		<li>2010: 
			<a href="BS-2010-04.asp">April</a> /
			<a href="BS-2010-05.asp">May</a> /
			<a href="BS-2010-07.asp">July</a> /
			<a href="BS-2010-11.asp">November</a> 			
 		</li>
		<li>2009: 
			<a href="BS-2009-01.asp">January</a> /			
			<a href="BS-2009-04.asp">April</a> /
			<a href="BS-2009-06.asp">June</a> / 
			<a href="BS-2009-11.asp">November</a>
 		</li>
		<li>2008: 
			<a href="BS-2008-02.asp">February</a> /
			<a href="BS-2008-11.asp">November</a>
		</li>
		<li>2007: 
			<a href="BS-2007-02.asp">February</a> /
  			<a href="BS-2007-04.asp">April</a> /  
			<a href="BS-2007-06.asp">June</a> /  
			<a href="BS-2007-09.asp">September</a> /  
			<a href="BS-2007-10.asp">October</a>  
		</li>
		<li>2006: 
			<a href="BS-2006-02.asp">February</a> / 
			<a href="BS-2006-04.asp">April</a> / 
			<a href="BS-2006-06.asp">June</a> /
			<a href="BS-2006-08.asp">August</a> /
                        <a href="BS-2006-10.asp">October</a> /
			<a href="BS-2006-12.asp">December</a>
		</li>
		<li>2005: 
			<a href="BS-2005-02.asp">February</a> /
			<a href="BS-2005-04.asp">April</a> / 
			<a href="BS-2005-05.asp">May</a> / 
			<a href="BS-2005-08.asp">August</a> / 
			<a href="BS-2005-09.asp">September</a> / 
			<a href="BS-2005-12.asp">December</a>
		</li>
		<li>2004: 
			<a href="BS-2004-02.asp">February</a> /
			<a href="BS-2004-03.asp">March</a> / 
			<a href="BS-2004-06.asp">June</a> /
			<a href="BS-2004-08.asp">August</a> /
			<a href="BS-2004-10.asp">October</a> /
			<a href="BS-2004-11.asp">November</a>
		</li>
		<li>2003: 
			<a href="BS-2003-01.asp">January</a> /
			<a href="BS-2003-03.asp">March</a> /
			<a href="BS-2003-05.asp">May</a> /
			<a href="BS-2003-08.asp">August</a> /
			<a href="BS-2003-10.asp">October</a> /
			<a href="BS-2003-12.asp">December</a>
		</li>
		<li>2002: 
			<a href="BS-2002-01.asp">January</a> /
			<a href="BS-2002-03.asp">March</a> /
			<a href="BS-2002-05.asp">May</a> /
			<a href="BS-2002-09.asp">September</a> /
			<a href="BS-2002-11.asp">November</a>
		</li>
		<li>2001: 
			<a href="BS-2001-03.asp">March</a> /
			<a href="BS-2001-05.asp">May</a> /
			<a href="BS-2001-07.asp">July</a> /
			<a href="BS-2001-09.asp">September</a> /
			<a href="BS-2001-11.asp">November</a>
		</li>
		<li>2000: 
			<a href="BS-2000-04.asp">April</a> /
			<a href="BS-2000-06.asp">June</a> /
			<a href="BS-2000-08.asp">August</a> /
			<a href="BS-2000-10.asp">October</a> /
			<a href="BS-2000-12.asp">December</a>
		</li>
		<li>1999:
			<a href="BS-1999-01.asp">January </a> /
			<a href="BS-1999-03.asp">March </a> /
			<a href="BS-1999-05.asp">May </a> /
			<a href="BS-1999-07.asp">July </a> /
			<a href="BS-1999-09.asp">September </a> /
			<a href="BS-1999-11.asp">November </a> /
			<a href="BS-1999-12.asp">December </a>
		</li>
		<li>1998: 
			<a href="BS-1998-11.asp">November</a>
		</li>
	</ul>
</td>

				</tr>
				</table>
			
			</td>
		</tr>
		<tr><td>&#160;</td></tr>
		</table>
		<!-- END CONTENT AREA -->
    </td>
	<td rowspan="2" width="5" align="left"><img src="http://www.tpc.org/tpc_common_library/images/trans.gif" width="5" border="0"></td>
</tr>
</table>

  <table width="100%" cellpadding="0" cellspacing="0" border="0">
  <tr>
    <td width="20%">
        <!-- *******************************************************************************************************************************-->
<!-- TPC Standard Certifications for HTML4 and CSS2                                                                                 -->
<!--                                                                                                                                --> 
<!-- 2014-02-07 AEH Created                                                                                                         -->
<!-- *******************************************************************************************************************************-->
<!-- BEGIN W3C Certification -->
  <p>
    <a href="http://validator.w3.org/check?uri=referer"><img src="http://www.w3.org/Icons/valid-xhtml10" alt="Valid XHTML 1.0 Transitional" height="31" width="88" /></a>
    <a href="http://jigsaw.w3.org/css-validator/check/referer"><img style="border:0;width:88px;height:31px" src="http://jigsaw.w3.org/css-validator/images/vcss" alt="Valid CSS!" /></a>
  </p>
<!-- END W3C Certification -->
    </td>
    <td align="center" class="copyright" width="65%">&#169;2001-2019 TPC.&#160;All rights reserved. Web-Design and Maintenance by <a href="http://www.HoteaSolutions.com" target="new">Hotea Solutions</a></td>
    <td align="center" width="15%">&#160;&#160;
      <span class="socialmedialogo">
        <a href="https://www.facebook.com/TPCbenchmarks/" title="Facebook"><img src="/tpc_common_library/images/facebook-logo.png" alt="Facebook" /></a>&#160; &#160; &#160;
      </span>
      <span class="socialmedialogo">
        <a href="https://www.linkedin.com/company/tpcbenchmarks/"  title="LinkedIn"><img src="/tpc_common_library/images/linkedin-logo.png" alt="LinkedIn" /></a>&#160; &#160; &#160;
      </span>
      <span class="socialmedialogo">
        <a href="https://twitter.com/TPCBenchmarks" title="Twitter"><img src="/tpc_common_library/images/twitter-logo.png" alt="Twitter" /></a>&#160; &#160; &#160;
      </span>
    </td>
  </tr>
  </table>

</body>
</html>

